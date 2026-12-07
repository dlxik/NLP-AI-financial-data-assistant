"""Script đóng gói & chạy thực nghiệm Giai đoạn 3 (B0, A, B, C, B1, D) theo ``protocol.mjs``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.pipelines.config import load_llm_config
from fin_assistant.pipelines.llm_client import create_llm_client
from fin_assistant.pipelines.phase3_runner import execute_phase3_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy các hệ thống B0/A/B/C/B1/D theo plan.json của TV4.")
    parser.add_argument("--session-dir", required=True, help="Thư mục phiên (vd runs/phase3/exp-001)")
    parser.add_argument("--config", default="configs/llm.phase3.ollama.json", help="Cấu hình LLM cố định")
    parser.add_argument("--facts", required=True, help="CSV Snapshot long đã chốt (không truyền Gold)")
    parser.add_argument("--wide-csv", help="CSV bảng wide Snapshot v1.0 cho Phương pháp A")
    parser.add_argument("--raw-csv", help="CSV thô chưa chuẩn hóa cho thí nghiệm phụ B1")
    parser.add_argument("--duckdb", help="Đường dẫn file DuckDB cho thí nghiệm phụ D")
    parser.add_argument("--method-c-prompt", help="Đường dẫn file prompt đóng băng cho Phương pháp C")
    parser.add_argument("--out", help="Đường dẫn raw.jsonl; mặc định <session-dir>/raw.jsonl")
    parser.add_argument("--methods", help="Danh sách phương pháp (vd B0,A,B,C,B1,D)")
    args = parser.parse_args()

    session_dir = Path(args.session_dir)
    plan_path = session_dir / "plan.json"
    questions_path = session_dir / "questions.for-runner.json"
    out_path = Path(args.out) if args.out else (session_dir / "raw.jsonl")

    cfg = load_llm_config(Path(args.config))
    client = create_llm_client(cfg) if cfg.provider != "mock" else None
    _, _, vn30 = load_reference_tables()
    facts_df = pd.read_csv(Path(args.facts))
    wide_df = pd.read_csv(Path(args.wide_csv)) if args.wide_csv else None
    raw_csv_path = Path(args.raw_csv) if args.raw_csv else None
    duckdb_path = Path(args.duckdb) if args.duckdb else None
    c_prompt = Path(args.method_c_prompt).read_text(encoding="utf-8") if args.method_c_prompt else None
    m_filter = {m.strip() for m in args.methods.split(",") if m.strip()} if args.methods else None

    summary = execute_phase3_plan(
        plan_path=plan_path,
        questions_path=questions_path,
        facts_df=facts_df,
        companies_df=vn30,
        llm_config=cfg,
        llm_client=client,
        raw_out_path=out_path,
        detail_log_dir=session_dir / "detail_logs",
        methods_filter=m_filter,
        wide_df=wide_df,
        raw_csv_path=raw_csv_path,
        duckdb_path=duckdb_path,
        method_c_prompt=c_prompt,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
