"""Chạy truy vấn chuẩn của người gán nhãn qua bộ thực thi C (thí nghiệm chẩn đoán, Đề cương mục 6.5).

Đầu vào:

* ``--register``: sổ chẩn đoán của TV4 (``runs/phase3/diagnostics/register.json``, danh sách ca ``DX…``
  ghi bằng ``benchmark/phase3/diagnostics.mjs``). Bộ chạy chỉ đọc ``id``, ``question``, ``question_date``,
  ``origin_*``, ``status``, ``canonical_query``, ``gold_query`` — **không** đọc ``expected_result``.
* ``--canonical`` (tùy chọn): file truy vấn chuẩn riêng ``{"cases": [{"id", "canonical_query"}]}`` (hoặc
  danh sách), ghép vào sổ theo ``id`` — dùng khi người gán nhãn không ghi thẳng vào sổ.
* ``--facts``: CSV Snapshot đã chốt (cùng file ``run_phase3_experiment.py`` dùng).
* ``--session-dir`` (tùy chọn): thư mục phiên GĐ3 để lấy ``question_date`` của câu gốc qua
  ``origin_job_id`` → ``plan.json`` → ``questions.for-runner.json`` khi ca không ghi ngày.

Đầu ra (thư mục ``--out``, không ghi đè): ``predictions.jsonl`` (Output Contract, ``pipeline="C-diag"``,
TV5 chấm bằng Bộ chấm như lượt chạy thường), ``records.jsonl`` (chuyển đổi / bộ thực thi / cây trên dữ
liệu cho từng ca), ``summary.json``. Không chấm đúng sai.

Ví dụ::

    python scripts/run_diagnostic_queries.py --register runs/phase3/diagnostics/register.json \\
        --facts data/snapshots/vn30_v1.0.csv --session-dir runs/phase3/experiment-001 \\
        --out runs/phase3/diagnostics/run-001
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.etl.semantic_adapter import build_fact_store  # noqa: E402
from fin_assistant.method_c import run_register  # noqa: E402
from fin_assistant.method_c.diagnostics import summarize  # noqa: E402

READ_FIELDS = ("id", "split", "origin_split", "origin_job_id", "question", "question_date", "status",
               "canonical_query", "gold_query")


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_cases(register: Path, canonical: Path | None) -> list[dict[str, Any]]:
    raw = _load_json(register)
    raw = raw.get("cases", raw) if isinstance(raw, dict) else raw
    if not isinstance(raw, list):
        raise SystemExit(f"{register}: cần danh sách ca")
    # Chỉ giữ trường bộ chạy cần — expected_result / source_cell_ids của người gán nhãn không đi tiếp.
    cases = [{k: c[k] for k in READ_FIELDS if k in c} for c in raw]
    if canonical:
        extra = _load_json(canonical)
        extra = extra.get("cases", extra) if isinstance(extra, dict) else extra
        by_id = {str(e["id"]): e["canonical_query"] for e in extra if "canonical_query" in e}
        for c in cases:
            if str(c.get("id")) in by_id:
                if "canonical_query" in c and c["canonical_query"] != by_id[str(c["id"])]:
                    raise SystemExit(f"{c['id']}: canonical_query trong sổ và trong --canonical khác nhau")
                c["canonical_query"] = by_id[str(c["id"])]
    ids = [c.get("id") for c in cases]
    if len(ids) != len(set(ids)):
        raise SystemExit("sổ có id trùng")
    return cases


def question_dates_from_session(session_dir: Path) -> dict[str, str]:
    """origin_job_id → question_date (chỉ từ plan + gói câu hỏi, không chạm Gold)."""
    plan = _load_json(session_dir / "plan.json")
    packets = {str(p["question_id"]): p for p in _load_json(session_dir / "questions.for-runner.json")}
    out = {}
    for job in plan["jobs"]:
        date = packets.get(str(job["question_id"]), {}).get("question_date")
        if date:
            out[str(job["job_id"])] = date
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Chạy truy vấn chuẩn (mục 6.5) qua bộ thực thi C.")
    ap.add_argument("--register", type=Path, required=True)
    ap.add_argument("--canonical", type=Path)
    ap.add_argument("--facts", type=Path, required=True, help="CSV Snapshot đã chốt")
    ap.add_argument("--companies", type=Path, help="CSV danh mục công ty; mặc định bảng tham chiếu VN30")
    ap.add_argument("--session-dir", type=Path)
    ap.add_argument("--question-date", help="ngày hỏi mặc định khi ca và phiên đều không có")
    ap.add_argument("--include-pending", action="store_true", help="chạy cả ca pending_annotation")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)

    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit(f"{args.out} đã có dữ liệu — không ghi đè lượt chạy chẩn đoán")
    cases = load_cases(args.register, args.canonical)
    if args.session_dir:
        dates = question_dates_from_session(args.session_dir)
        for c in cases:
            if not c.get("question_date") and str(c.get("origin_job_id")) in dates:
                c["question_date"] = dates[str(c["origin_job_id"])]

    facts = pd.read_csv(args.facts)
    if args.companies:
        companies = pd.read_csv(args.companies)
    else:
        from fin_assistant.etl.pilot_snapshot import load_reference_tables
        companies = load_reference_tables()[2]
    store = build_fact_store(facts, companies)

    runs = run_register(cases, lambda _c: store, default_question_date=args.question_date,
                        only_annotated=not args.include_pending)
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out / "predictions.jsonl", "x", encoding="utf-8") as f:
        for r in runs:
            if r.prediction is not None:
                f.write(json.dumps(r.prediction, ensure_ascii=False) + "\n")
    with open(args.out / "records.jsonl", "x", encoding="utf-8") as f:
        for r in runs:
            f.write(json.dumps(r.record, ensure_ascii=False) + "\n")
    summary = summarize(runs)
    summary["inputs"] = {"register": str(args.register), "canonical": str(args.canonical) if args.canonical else None,
                         "facts": str(args.facts)}
    with open(args.out / "summary.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
