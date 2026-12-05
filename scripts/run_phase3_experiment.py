"""Script đóng gói & chạy thực nghiệm Giai đoạn 3 (B0, A, B, C) theo ``protocol.mjs``."""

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
    parser = argparse.ArgumentParser(description="Chạy các hệ thống B0/A/B/C theo plan.json của TV4.")
    parser.add_argument("--session-dir", required=True, help="Thư mục phiên (vd runs/phase3/exp-001)")
    parser.add_argument("--config", default="configs/llm.ollama.json", help="Cấu hình LLM cố định")
    parser.add_argument("--facts", required=True, help="CSV Snapshot đã chốt (không truyền Gold)")
    parser.add_argument("--out", help="Đường dẫn raw.jsonl; mặc định <session-dir>/raw.jsonl")
    parser.add_argument("--methods", help="Danh sách phương pháp cách nhau bởi dấu phẩy (vd B0,A,B,C)")
    args = parser.parse_args()

    session_dir = Path(args.session_dir)
    plan_path = session_dir / "plan.json"
    questions_path = session_dir / "questions.for-runner.json"
    out_path = Path(args.out) if args.out else (session_dir / "raw.jsonl")

    cfg = load_llm_config(Path(args.config))
    client = create_llm_client(cfg) if cfg.provider != "mock" else None
    _, _, vn30 = load_reference_tables()
    facts_df = pd.read_csv(Path(args.facts))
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
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
