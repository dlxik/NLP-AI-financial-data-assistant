"""Chạy thử luồng tích hợp GĐ1: ETL (TV1) → B0 (TV2) → Output Contract (TV3) → Bộ chấm (TV5)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_snapshot import (
    build_pilot_fact_dataframe,
    load_reference_tables,
)
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import score_batch
from fin_assistant.evaluation.io import load_gold
from fin_assistant.pipelines.adapters import b0_answer_to_pipeline_output
from fin_assistant.pipelines.contract import validate_output_contract


PILOT_TICKERS = ("FPT", "HPG", "MWG", "TCB", "VCB")


def run_pilot_b0_integration(
    *,
    policy: str = "default",
    pred_out: Path = Path("runs/pilot_b0_predictions.jsonl"),
    report_out: Path = Path("runs/pilot_b0_score_report.json"),
) -> dict[str, Any]:
    cells, sources, vn30 = load_reference_tables()
    full_facts = pd.read_csv("data/reference/tv4_evidence_fact_financials_v0.1.csv")
    full_store = build_fact_store(full_facts, vn30, keep_only=True, tickers=list(PILOT_TICKERS))

    questions = json.loads(
        Path("benchmark/phase1/pilot_questions.json").read_text(encoding="utf-8")
    )
    gold = load_gold("benchmark/phase1/evaluation/gold.json")

    predictions: list[dict[str, Any]] = []
    contract_errors: dict[str, list[str]] = {}

    for q in questions:
        qid = str(q["id"])
        excluded = set(q.get("excluded_cell_ids") or ())
        if excluded:
            sub_cells = [c for c in cells if c["id"] not in excluded]
            sub_df = build_pilot_fact_dataframe(sub_cells, sources, vn30)
            store = build_fact_store(sub_df, vn30, keep_only=True, tickers=list(PILOT_TICKERS))
        else:
            store = full_store

        b0 = B0System(store, policy=policy, roe_clarification_metric="roe_total")  # quy ước pilot GĐ1
        ans = b0.answer(q["question"], question_date=q.get("question_date"))
        out = b0_answer_to_pipeline_output(ans, question_id=qid)
        errs = validate_output_contract(out)
        if errs:
            contract_errors[qid] = errs
        predictions.append(out.to_dict())

    pred_out.parent.mkdir(parents=True, exist_ok=True)
    pred_out.write_text(
        "\n".join(json.dumps(p, ensure_ascii=False) for p in predictions) + "\n",
        encoding="utf-8",
    )

    score_report = score_batch(gold, predictions).to_dict()

    # Chạy thêm các ca tấn công bộ chấm của TV5 để kiểm chứng.
    attack_data = json.loads(
        Path("evaluation/fixtures/attack_cases.json").read_text(encoding="utf-8")
    )
    attack_summary: dict[str, Any] = {}
    for attack in attack_data["attacks"]:
        attack_gold = load_gold_from_list(attack["gold"])
        res = score_batch(attack_gold, attack["predictions"]).to_dict()
        attack_summary[attack["name"]] = {
            "behavior_accuracy": res["behavior_accuracy"],
            "silent_wrong_count": res["silent_wrong_count"],
        }

    summary = {
        "policy": policy,
        "total_questions": len(questions),
        "contract_valid_count": len(questions) - len(contract_errors),
        "contract_errors": contract_errors,
        "score_summary": {k: v for k, v in score_report.items() if k != "cases"},
        "failed_cases": [
            {
                "question_id": c["question_id"],
                "expected_status": c["expected_status"],
                "predicted_status": c["predicted_status"],
                "errors": c["errors"],
            }
            for c in score_report["cases"]
            if not c["behavior_correct"]
        ],
        "attack_suite": attack_summary,
    }
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def load_gold_from_list(records: list[dict[str, Any]]):
    from fin_assistant.evaluation.models import GoldCase

    return [GoldCase.from_dict(r) for r in records]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy thử tích hợp B0 + Output Contract + TV5 trên 30 câu pilot.")
    parser.add_argument("--policy", default="default", choices=("default", "clarify"))
    parser.add_argument("--pred-out", default="runs/pilot_b0_predictions.jsonl")
    parser.add_argument("--report-out", default="runs/pilot_b0_score_report.json")
    args = parser.parse_args()

    summary = run_pilot_b0_integration(
        policy=args.policy,
        pred_out=Path(args.pred_out),
        report_out=Path(args.report_out),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
