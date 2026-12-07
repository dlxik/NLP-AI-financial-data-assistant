"""Bộ chạy thí nghiệm Giai đoạn 3 tương thích giao thức ``benchmark/phase3/protocol.mjs``.

Hỗ trợ chạy các hệ thống ``B0``, ``A``, ``B``, ``C`` (và ``B1``/``D``) theo đúng lịch ``plan.json`` +
gói câu hỏi ``questions.for-runner.json`` (tuyệt đối không đọc Gold), với hai chế độ:
- ``first_pass``: 1 lượt đầu, không tự sửa (`max_llm_calls <= 1`, hoặc `0` với B0).
- ``repair``: tự sửa trong ngân sách `max_llm_calls` cố định của job.
Xuất log JSONL đúng định dạng cho ``node benchmark/phase3/protocol.mjs collect``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd

from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.pipelines.auxiliary import MethodB1Pipeline, MethodDPipeline
from fin_assistant.pipelines.config import LLMConfig
from fin_assistant.pipelines.llm_client import LLMClient
from fin_assistant.pipelines.logging import RunLogger
from fin_assistant.pipelines.methods import MethodAPipeline, MethodBPipeline
from fin_assistant.pipelines.runner import PilotRunResult
from fin_assistant.pipelines.wide_table import normalize_wide_dataframe


def build_protocol_record(
    *,
    job: dict[str, Any],
    raw_response: str,
    output_dict: dict[str, Any] | None,
    error_type: str | None,
    latency_ms: float,
    num_llm_calls: int,
    prompt_tokens: int,
    completion_tokens: int,
    estimated_cost_usd: float | None = None,
) -> dict[str, Any]:
    """Đóng gói 1 dòng JSONL khớp kiểm tra của ``benchmark/phase3/protocol.mjs collect``."""
    total_tokens = int(prompt_tokens) + int(completion_tokens)
    meta: dict[str, Any] = {
        "latency_ms": round(max(0.0, float(latency_ms)), 3),
        "num_llm_calls": int(num_llm_calls),
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "total_tokens": total_tokens,
    }
    if estimated_cost_usd is not None:
        meta["estimated_cost_usd"] = estimated_cost_usd

    return {
        "job_id": str(job["job_id"]),
        "method": str(job["method"]),
        "mode": str(job["mode"]),
        "run": int(job["run"]),
        "seed": int(job["seed"]),
        "question_id": str(job["question_id"]),
        "raw_response": raw_response,
        "output": output_dict if not error_type else None,
        "error_type": error_type,
        "execution_meta": meta,
    }


def run_result_to_protocol_record(
    job: dict[str, Any],
    res: PilotRunResult,
    config: LLMConfig,
) -> dict[str, Any]:
    """Chuyển ``PilotRunResult`` từ runner A/B/C/B1/D sang bản ghi giao thức GĐ3."""
    rec = res.log_record
    err_type = None if res.is_valid else (rec.error_type or "contract_validation_error")
    out_dict = res.output.to_dict() if res.is_valid and res.output is not None else None
    cost = config.estimate_cost_usd(rec.prompt_tokens, rec.completion_tokens)
    return build_protocol_record(
        job=job,
        raw_response=rec.raw_response,
        output_dict=out_dict,
        error_type=err_type,
        latency_ms=rec.latency_ms,
        num_llm_calls=rec.num_llm_calls,
        prompt_tokens=rec.prompt_tokens,
        completion_tokens=rec.completion_tokens,
        estimated_cost_usd=cost,
    )


def execute_phase3_plan(
    *,
    plan_path: Path,
    questions_path: Path,
    facts_df: pd.DataFrame,
    companies_df: pd.DataFrame,
    llm_config: LLMConfig,
    llm_client: LLMClient | None = None,
    raw_out_path: Path,
    detail_log_dir: Path | None = None,
    methods_filter: set[str] | None = None,
    wide_df: pd.DataFrame | None = None,
    raw_csv_path: Path | None = None,
    duckdb_path: Path | None = None,
    method_c_prompt: str | None = None,
) -> dict[str, Any]:
    """Thực thi danh sách job từ ``plan.json`` (B0, A, B, C, B1, D) và ghi ``raw.jsonl``."""
    from fin_assistant.b0.output import answer_contract
    from fin_assistant.b0.system import B0System
    from fin_assistant.method_c.pipeline import MethodCPipeline

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    packets = json.loads(questions_path.read_text(encoding="utf-8"))
    q_by_id = {str(p["question_id"]): p for p in packets}

    store = build_fact_store(facts_df, companies_df)
    b0_system = B0System(store, policy="default")

    def _logger(name: str) -> RunLogger | None:
        return RunLogger(detail_log_dir / f"{name}.jsonl") if detail_log_dir else None

    norm_wide = normalize_wide_dataframe(wide_df) if wide_df is not None else None
    pipelines: dict[str, Any] = {}
    if llm_client is not None:
        pipelines["A"] = MethodAPipeline(
            llm_config,
            llm_client,
            facts_df=facts_df,
            companies_df=companies_df,
            wide_df=norm_wide,
            logger=_logger("A"),
        )
        pipelines["B"] = MethodBPipeline(
            llm_config, llm_client, facts_df=facts_df, companies_df=companies_df, logger=_logger("B")
        )
        pipelines["C"] = MethodCPipeline(
            llm_config,
            llm_client,
            facts_df=facts_df,
            companies_df=companies_df,
            system_prompt=method_c_prompt,
            logger=_logger("C"),
        )
        raw_text = (
            raw_csv_path.read_text(encoding="utf-8")
            if raw_csv_path is not None
            else facts_df.to_csv(index=False)
        )
        pipelines["B1"] = MethodB1Pipeline(
            llm_config, llm_client, raw_csv_text=raw_text, logger=_logger("B1")
        )
        pipelines["D"] = MethodDPipeline(
            llm_config,
            llm_client,
            facts_df=facts_df,
            companies_df=companies_df,
            duckdb_path=duckdb_path,
            logger=_logger("D"),
        )

    raw_out_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    counts_by_method: dict[str, int] = {}

    for job in plan["jobs"]:
        method = str(job["method"])
        if methods_filter and method not in methods_filter:
            continue

        qid = str(job["question_id"])
        pkt = q_by_id[qid]
        qtext = str(pkt["question"])
        qdate = pkt.get("question_date")
        seed = int(job["seed"])
        max_calls = int(job["max_llm_calls"])

        if method == "B0":
            t0 = time.perf_counter()
            out = answer_contract(b0_system, qtext, question_id=qid, question_date=qdate)
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            raw_text = out.message or json.dumps(out.to_dict(), ensure_ascii=False)
            rec = build_protocol_record(
                job=job,
                raw_response=raw_text,
                output_dict=out.to_dict(),
                error_type=None,
                latency_ms=lat_ms,
                num_llm_calls=0,
                prompt_tokens=0,
                completion_tokens=0,
            )
        else:
            if method not in pipelines:
                raise ValueError(f"LLMClient is required to execute method '{method}'")
            repair_budget = max(0, max_calls - 1) if job["mode"] == "repair" else 0
            res = pipelines[method].run_question(
                question_id=qid,
                question_text=qtext,
                question_date=qdate,
                run_id=str(job["job_id"]),
                seed_override=seed,
                max_repair_calls_override=repair_budget,
            )
            rec = run_result_to_protocol_record(job, res, llm_config)

        records.append(rec)
        counts_by_method[method] = counts_by_method.get(method, 0) + 1

    raw_out_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )
    return {
        "total_jobs_executed": len(records),
        "counts_by_method": counts_by_method,
        "raw_out_path": str(raw_out_path),
    }
