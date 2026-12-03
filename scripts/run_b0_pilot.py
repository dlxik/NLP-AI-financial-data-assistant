"""Chạy B0 trên 30 câu pilot (snapshot TV1 → Semantic Layer) và chấm bằng bộ chấm TV5.

Ví dụ::

    python scripts/run_b0_pilot.py                       # ghi runs/b0_pilot/, in tóm tắt
    python scripts/run_b0_pilot.py --policy clarify      # chính sách hỏi lại (RQ3)
    python scripts/run_b0_pilot.py --no-score            # chỉ xuất predictions

Dự đoán được sinh xong **trước** khi đọc Gold; Gold chỉ dùng để chấm.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fin_assistant.b0.pilot import DEFAULT_QUESTIONS, load_questions, run_pilot
from fin_assistant.etl.pilot_snapshot import ROOT

DEFAULT_GOLD = ROOT / "benchmark/phase1/evaluation/gold.json"
DEFAULT_OUT = ROOT / "runs/b0_pilot"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--policy", choices=("default", "clarify"), default="default")
    parser.add_argument("--no-score", action="store_true")
    parser.add_argument("--facts", type=Path, help="CSV fact_financials nội bộ để chạy trên snapshot đầy đủ")
    args = parser.parse_args()

    results = run_pilot(load_questions(args.questions), policy=args.policy, facts_path=args.facts)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    pred_path = args.out_dir / f"predictions_{args.policy}.jsonl"
    with pred_path.open("w", encoding="utf-8") as fh:
        for output, _ in results:
            fh.write(json.dumps(output.to_dict(), ensure_ascii=False) + "\n")

    invalid = {o.question_id: errs for o, errs in results if errs}
    print(f"B0 ({args.policy}): {len(results)} câu → {pred_path}")
    print(f"Output Contract hợp lệ: {len(results) - len(invalid)}/{len(results)}")
    for qid, errs in invalid.items():
        print(f"  {qid}: {'; '.join(errs)}")
    if args.no_score:
        return 1 if invalid else 0

    from fin_assistant.evaluation import score_batch
    from fin_assistant.evaluation.io import load_gold

    report = score_batch(load_gold(args.gold), [o.to_dict() for o, _ in results]).to_dict()
    score_path = args.out_dir / f"scores_{args.policy}.json"
    score_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    keys = ("N", "A", "W", "correct_answers", "silent_wrong_count", "behavior_correct_count",
            "unnecessary_clarification_count", "row_total", "row_correct")
    print("Chấm (TV5 scorer v1): " + ", ".join(f"{k}={report[k]}" for k in keys))
    for case in report["cases"]:
        if not case["behavior_correct"]:
            print(f"  {case['question_id']}: kỳ vọng {case['expected_status']}, B0 {case['predicted_status']}"
                  f" — {'; '.join(case['errors'])}")
    print(f"Báo cáo chấm: {score_path}")
    return 1 if invalid else 0


if __name__ == "__main__":
    sys.exit(main())
