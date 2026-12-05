"""CLI chấm một file kết quả theo Gold.

Ví dụ: python scripts/score_results.py --gold gold.json --pred predictions.jsonl
"""

from __future__ import annotations

import argparse
import json

from fin_assistant.evaluation import score_batch, score_batch_by_family
from fin_assistant.evaluation.io import load_gold, load_records


def main() -> int:
    parser = argparse.ArgumentParser(description="Chấm kết quả Financial Data Assistant")
    parser.add_argument("--gold", required=True, help="Gold JSON/JSONL")
    parser.add_argument("--pred", required=True, help="Prediction JSON/JSONL")
    parser.add_argument("--output", help="Ghi báo cáo JSON; mặc định in stdout")
    parser.add_argument("--by-family", action="store_true", help="Scorer v1.1: statistics by family")
    args = parser.parse_args()

    gold = load_gold(args.gold)
    predictions = load_records(args.pred)
    report = (score_batch_by_family(gold, predictions) if args.by_family
              else score_batch(gold, predictions).to_dict())
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        from pathlib import Path

        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
