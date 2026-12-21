"""Thử ngoại tuyến việc chuyển câu đơn giản cho B0, câu còn lại cho C2.2. Không gọi mô hình, không mở câu giữ riêng.

Chạy từ gốc repo, cần Snapshot v2.0 và dev-27-v1.1.zip:
    python scripts/route_phase4_offline.py
Dev 27 chạy trên Snapshot v2.0, Dev 38 chạy trên nguồn pdf-candidate. Nhãn kỳ chấm theo mục 4.1 của kế hoạch vòng 2.
"""

from __future__ import annotations

import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from fin_assistant.b0.output import to_pipeline_output  # noqa: E402
from fin_assistant.b0.system import B0System  # noqa: E402
from fin_assistant.c22.router import ROUTER_VERSION, route  # noqa: E402
from fin_assistant.etl.pilot_snapshot import load_reference_tables  # noqa: E402
from fin_assistant.etl.semantic_adapter import build_fact_store  # noqa: E402
from fin_assistant.evaluation import GoldCase  # noqa: E402
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict  # noqa: E402
from scripts.probe_c22_paraphrases import CASES as PARAPHRASES  # noqa: E402
from scripts.run_phase4_c22_eval import score_phase4_case  # noqa: E402
from scripts.tv4_dev38 import fixed_dev38  # noqa: E402

SNAPSHOT = ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
DEV27_PATHS = (ROOT / "runs/phase4/tv4-v1/handoff/dev-27-v1.1.zip", ROOT / "runs/phase4/dev-27-v1.1.zip")
B0_SILENT_WRONG = {"D402", "D404", "D406", "D407", "D410", "D411", "D412", "D417", "D425"}
BALANCE_ONLY = {"D401", "D402", "D403", "D407", "D408", "D409", "D422", "D423", "D424"}


def _evaluate(b0: B0System, qid: str, question: str, date: str, gold: dict[str, Any], group: str) -> dict[str, Any]:
    decision = route(b0, question, date)
    out = to_pipeline_output(decision.b0_answer, question_id=qid).to_dict()
    year = str(gold["period"])[2:]
    if qid in BALANCE_ONLY and out["period"] in (f"{year}Q4", f"{year}-12-31"):
        out["period"] = gold["period"]  # số dư cuối năm: ba nhãn chỉ cùng một thời điểm
    score = score_phase4_case(GoldCase.from_dict(gold), out)
    return {"group": group, "id": qid, "target": decision.target, "reason": decision.reason,
            "b0_correct": score.behavior_correct, "b0_silent_wrong": score.silent_wrong, "question": question}


def evaluate() -> list[dict[str, Any]]:
    rows = []
    store38, cases38, _ = fixed_dev38(True)
    b0 = B0System(store38)
    for case in cases38:
        rows.append(_evaluate(b0, case["id"], case["question"], case["question_date"], dev_case_to_gold_dict(case), "Dev 38"))

    with zipfile.ZipFile(next(p for p in DEV27_PATHS if p.is_file())) as zf:
        questions = {q["question_id"]: q for q in json.loads(zf.read("questions.for-runner.json"))}
        golds = {g["question_id"]: g | {"metric": g["metric"] or "__non_empty__"} for g in json.loads(zf.read("gold.json"))}
    b0 = B0System(build_fact_store(pd.read_csv(SNAPSHOT, low_memory=False), load_reference_tables()[2]))
    for qid, q in questions.items():
        rows.append(_evaluate(b0, qid, q["question"], q["question_date"], golds[qid], "Dev 27"))
    for qid, _, _, variants in PARAPHRASES:
        for text in variants:
            rows.append(_evaluate(b0, qid, text, questions[qid]["question_date"], golds[qid], "24 cách hỏi khác"))
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rows = evaluate()
    for r in rows:
        b0 = "đúng" if r["b0_correct"] else "sai âm thầm" if r["b0_silent_wrong"] else "không trả lời đúng"
        print(f"{r['group']} | {r['id']} | {r['target']} | B0 {b0} | {r['reason']}")
    print(f"\n{ROUTER_VERSION}\n| Bộ câu | Số câu | Sang B0 | B0 đúng | B0 sai âm thầm | Sang C2.2 | B0 đúng nhưng vẫn sang C2.2 | Sai âm thầm của B0 đã tránh |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for group in dict.fromkeys(r["group"] for r in rows):
        c = Counter((r["target"], "ok" if r["b0_correct"] else "silent" if r["b0_silent_wrong"] else "other")
                    for r in rows if r["group"] == group)
        to_b0, to_c22 = (sum(n for (t, _), n in c.items() if t == target) for target in ("B0", "C2.2"))
        print(f"| {group} | {to_b0 + to_c22} | {to_b0} | {c['B0', 'ok']} | {c['B0', 'silent']} | {to_c22} | {c['C2.2', 'ok']} | {c['C2.2', 'silent']} |")
    silent = {r["id"] for r in rows if r["group"] == "Dev 27" and r["b0_silent_wrong"]}
    print("\n9 câu B0 sai âm thầm khớp kế hoạch:", silent == B0_SILENT_WRONG)
    leaked = sorted(r["id"] for r in rows if r["target"] == "B0" and not r["b0_correct"])
    print("Câu chuyển cho B0 mà B0 không đúng:", leaked or "không có")
    return 1 if leaked or silent != B0_SILENT_WRONG else 0


if __name__ == "__main__":
    raise SystemExit(main())
