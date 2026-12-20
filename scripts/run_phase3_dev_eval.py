"""Đánh giá các hệ thống trên tập Dev công khai GĐ2 (38 câu thật + 20 câu giả lập) — TV3 GĐ3."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from fin_assistant.b0.output import answer_contract
from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_snapshot import ROOT, load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import GoldCase, score_batch_by_family
from fin_assistant.method_c.pipeline import MethodCPipeline
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict
from fin_assistant.pipelines.config import load_llm_config
from fin_assistant.pipelines.llm_client import create_llm_client
from fin_assistant.pipelines.logging import RunLogger
from fin_assistant.pipelines.methods import MethodAPipeline, MethodBPipeline
from fin_assistant.method_c.language import C_LANGUAGE_VERSION
from fin_assistant.method_c.v2 import VERSION as POSTHOC_VERSION


def run_dev_eval(
    *,
    facts_path: Path,
    wide_path: Path | None,
    config_path: Path,
    methods: tuple[str, ...],
    out_dir: Path,
    limit: int | None = None,
    posthoc: bool = False,
    c_version: str | None = None,
) -> dict[str, Any]:
    if c_version and not posthoc:
        raise ValueError("--c-version requires --posthoc")
    _, _, vn30 = load_reference_tables()
    facts_df = pd.read_csv(facts_path)
    wide_df = pd.read_csv(wide_path) if wide_path else None
    store = build_fact_store(facts_df, vn30)

    real_cases = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_text(encoding="utf-8"))
    if limit is not None:
        real_cases = real_cases[:limit]

    gold = [GoldCase.from_dict(dev_case_to_gold_dict(item)) for item in real_cases]
    cfg = load_llm_config(config_path)
    need_llm = any(m != "B0" for m in methods)
    client = create_llm_client(cfg) if need_llm else None

    if posthoc and out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError("Use a new output directory for the post-hoc evaluation")
    out_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "facts_path": str(facts_path),
        "question_count": len(real_cases),
        "methods": {},
    }

    for method in methods:
        preds: list[dict[str, Any]] = []
        if method == "B0":
            b0 = B0System(store, policy="default")
            for q in real_cases:
                out = answer_contract(b0, q["question"], question_id=q["id"], question_date=q.get("question_date"))
                preds.append(out.to_dict())
            log_summary = {"total_runs": len(preds), "total_llm_calls": 0, "total_tokens": 0}
        else:
            assert client is not None
            logger = RunLogger(out_dir / f"dev_{method.lower()}_runs.jsonl")
            if method == "A":
                pipe: Any = MethodAPipeline(
                    cfg, client, facts_df=facts_df, companies_df=vn30, wide_df=wide_df, logger=logger, business_checks=posthoc
                )
            elif method == "B":
                pipe = MethodBPipeline(cfg, client, facts_df=facts_df, companies_df=vn30, logger=logger, business_checks=posthoc)
            elif method == "C":
                pipe = MethodCPipeline(cfg, client, facts_df=facts_df, companies_df=vn30, logger=logger,
                                       language_version=c_version or (POSTHOC_VERSION if posthoc else C_LANGUAGE_VERSION))
            else:
                raise ValueError(f"Unsupported dev eval method: {method!r}")

            for q in real_cases:
                res = pipe.run_question(
                    question_id=q["id"],
                    question_text=q["question"],
                    question_date=q.get("question_date"),
                )
                preds.append(res.to_scorer_record())
            log_summary = logger.summarize()

        pred_file = out_dir / f"dev_{method.lower()}_predictions.jsonl"
        pred_file.write_text(
            "\n".join(json.dumps(p, ensure_ascii=False) for p in preds) + "\n", encoding="utf-8"
        )
        scored = score_batch_by_family(gold, preds)
        summary["methods"][method] = {
            "overall": scored["overall"],
            "by_family": scored["by_family"],
            "log_summary": log_summary,
            "predictions_path": str(pred_file),
        }

    (out_dir / "dev_eval_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy đánh giá B0/A/B/C trên tập Dev thực tế (GĐ3).")
    parser.add_argument("--facts")
    parser.add_argument("--wide-csv", default="")
    parser.add_argument("--config", default="configs/llm.phase3.ollama.json")
    parser.add_argument("--methods", default="B0")
    parser.add_argument("--out-dir")
    parser.add_argument("--c-version", choices=["c-query-2.0", "c-query-2.1"])
    parser.add_argument("--posthoc", action="store_true", help="Enable C2 and A/B business checks on Dev")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    methods = tuple(m.strip().upper() for m in args.methods.split(",") if m.strip())
    summary = run_dev_eval(
        facts_path=Path(args.facts or ("data/snapshots/v2.0/fact_financials_vn30_v2.0.csv" if args.posthoc
                                     else "data/reference/tv4_evidence_fact_financials_v0.1.csv")),
        wide_path=Path(args.wide_csv) if args.wide_csv else None,
        config_path=Path(args.config),
        methods=methods,
        out_dir=Path(args.out_dir or ("runs/phase4/dev" if args.posthoc else "runs/phase3_dev")),
        limit=args.limit, posthoc=args.posthoc, c_version=args.c_version,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
