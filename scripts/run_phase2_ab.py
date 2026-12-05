"""Chạy batch Phương pháp A và Phương pháp B (TV3 — Giai đoạn 2)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.pipelines.config import LLMConfig, load_llm_config
from fin_assistant.pipelines.llm_client import MockLLMClient, create_llm_client
from fin_assistant.pipelines.logging import RunLogger
from fin_assistant.pipelines.methods import MethodAPipeline, MethodBPipeline


def _offline_mock_responder(method: str):
    def _respond(_system: str, user_prompt: str, _cfg: LLMConfig) -> str:
        if method == "A":
            return json.dumps(
                {
                    "python_code": (
                        "sub = df[(df['ticker']=='FPT') & (df['period']=='2024Q4')]\n"
                        "val = float(sub['net_revenue'].iloc[0]) if not sub.empty else None\n"
                        "if val is None:\n"
                        "    result = {'status': 'missing_data', 'answer_type': 'action', 'metric': 'net_revenue', "
                        "'ticker': 'FPT', 'period': '2024Q4', 'warnings': [{'code': 'missing_input', "
                        "'message': 'Missing FPT 2024Q4 net_revenue', 'ticker': 'FPT', 'period': '2024Q4', "
                        "'item_code': 'IS.NET_REVENUE', 'severity': 'warning'}]}\n"
                        "else:\n"
                        "    result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_revenue', "
                        "'ticker': 'FPT', 'period': '2024Q4', 'value': val, 'unit': 'VND'}\n"
                    )
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "python_code": (
                    "res = get_metric('net_revenue', 'FPT', '2024Q4')\n"
                    "result = to_dict(res)\n"
                )
            },
            ensure_ascii=False,
        )

    return _respond


def run_batch_ab(
    *,
    config_path: Path,
    facts_path: Path,
    questions_path: Path,
    out_dir: Path,
    method: str = "both",
    live: bool = False,
    limit: int | None = None,
) -> dict[str, Any]:
    cfg = load_llm_config(config_path)
    _, _, vn30 = load_reference_tables()
    facts_df = pd.read_csv(facts_path)
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    if limit is not None:
        questions = questions[:limit]

    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"config": str(config_path), "live": live, "methods": {}}

    for m in ("A", "B") if method == "both" else (method.upper(),):
        client = create_llm_client(cfg) if live else MockLLMClient(responder=_offline_mock_responder(m))
        logger = RunLogger(out_dir / f"method_{m.lower()}_runs.jsonl")
        if m == "A":
            pipe: Any = MethodAPipeline(cfg, client, facts_df=facts_df, companies_df=vn30, logger=logger)
        else:
            pipe = MethodBPipeline(cfg, client, facts_df=facts_df, companies_df=vn30, logger=logger)

        results = pipe.run_batch(questions)
        pred_path = out_dir / f"method_{m.lower()}_predictions.jsonl"
        pred_path.write_text(
            "\n".join(json.dumps(r.to_scorer_record(), ensure_ascii=False) for r in results) + "\n",
            encoding="utf-8",
        )
        summary["methods"][m] = {
            "total": len(results),
            "valid": sum(1 for r in results if r.is_valid),
            "predictions_path": str(pred_path),
            "log_summary": logger.summarize(),
        }

    (out_dir / "batch_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy batch Phương pháp A & B (GĐ2).")
    parser.add_argument("--config", default="configs/llm.ollama.json")
    parser.add_argument("--facts", default="data/reference/tv4_evidence_fact_financials_v0.1.csv")
    parser.add_argument("--questions", default="benchmark/dev/phase2/real-cases.json")
    parser.add_argument("--out-dir", default="runs/phase2_ab")
    parser.add_argument("--method", default="both", choices=("a", "b", "both"))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    res = run_batch_ab(
        config_path=Path(args.config),
        facts_path=Path(args.facts),
        questions_path=Path(args.questions),
        out_dir=Path(args.out_dir),
        method=args.method,
        live=args.live,
        limit=args.limit,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
