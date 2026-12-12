"""Thí nghiệm phụ Giai đoạn 3 (TV3): Phương pháp B1 (LLM + CSV thô) và Phương pháp D (Text-to-SQL).

- **B1 (`MethodB1Pipeline`):** đưa toàn bộ CSV thô chưa chuẩn hóa vào prompt (tuyệt đối không
  lọc dòng theo đáp án), kiểm tra và ghi nhận rõ các câu vượt ``context_window_tokens``.
- **D (`MethodDPipeline`):** LLM sinh truy vấn ``SELECT`` chỉ đọc trên DuckDB (nếu cài ``duckdb``)
  hoặc SQLite chỉ đọc (fallback chuẩn Python), kèm bộ kiểm tra SQL an toàn trước khi chạy.
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pandas as pd

from fin_assistant.etl.semantic_adapter import to_fact_store_companies, to_fact_store_facts
from fin_assistant.pipelines.config import LLMConfig
from fin_assistant.pipelines.contract import (
    CONTRACT_VERSION,
    ExecutionMeta,
    PipelineOutput,
    pilot_response_schema,
    sql_or_contract_response_schema,
    validate_output_contract,
)
from fin_assistant.pipelines.llm_client import LLMClient
from fin_assistant.pipelines.logging import RunLogger, RunLogRecord
from fin_assistant.pipelines.runner import PilotRunResult, extract_json_object


_DANGEROUS_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|COPY|PRAGMA|EXEC|CALL|VACUUM)\b",
    re.IGNORECASE,
)


def estimate_tokens(text: str) -> int:
    """Ước lượng số token bảo thủ (~3.5 ký tự/token cho tiếng Việt + CSV)."""
    return max(1, (len(text) + 3) // 3)


def validate_readonly_sql(sql: str) -> str | None:
    """Chỉ cho phép đúng 1 câu lệnh SELECT / WITH ... SELECT; từ chối mọi lệnh ghi/hệ thống."""
    if not isinstance(sql, str) or not sql.strip():
        return "Empty SQL query"
    cleaned = sql.strip().rstrip(";").strip()
    if ";" in cleaned:
        return "Multiple SQL statements are not allowed"
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return "Only SELECT / WITH read-only queries are allowed"
    match = _DANGEROUS_SQL_RE.search(cleaned)
    if match:
        return f"Disallowed SQL keyword '{match.group(1).upper()}'"
    return None


B1_SYSTEM_PROMPT = (
    "Bạn là hệ thống thí nghiệm phụ B1. Dưới đây là toàn bộ bảng dữ liệu CSV thô chưa chuẩn hóa.\n"
    "Hãy đọc số liệu trực tiếp từ CSV (không tự bịa số), tính toán theo câu hỏi và trả về duy nhất "
    "một JSON object tuân theo Output Contract v0.1 (`status`, `answer_type`, `metric`, ...)."
)


@dataclass
class MethodB1Pipeline:
    """Thí nghiệm phụ B1: LLM + CSV thô (ghi nhận vượt context window, không lọc dòng theo đáp án)."""

    config: LLMConfig
    client: LLMClient
    raw_csv_text: str
    logger: RunLogger | None = None

    @classmethod
    def from_csv_file(
        cls,
        config: LLMConfig,
        client: LLMClient,
        csv_path: str | Path,
        *,
        logger: RunLogger | None = None,
    ) -> MethodB1Pipeline:
        return cls(
            config=config,
            client=client,
            raw_csv_text=Path(csv_path).read_text(encoding="utf-8"),
            logger=logger,
        )

    def run_question(
        self,
        question_id: str,
        question_text: str,
        *,
        question_date: str | None = None,
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
    ) -> PilotRunResult:
        rid = run_id or uuid.uuid4().hex[:12]
        active_cfg = replace(
            self.config,
            seed=seed_override if seed_override is not None else self.config.seed,
            max_repair_calls=(
                max_repair_calls_override
                if max_repair_calls_override is not None
                else self.config.max_repair_calls
            ),
            response_format=(
                self.config.response_format
                if self.config.response_format is not None
                else {"type": "json_schema", "json_schema": {"name": "method_b1_response", "schema": pilot_response_schema()}}
            ),
        )
        # Tuyệt đối không lọc dòng CSV theo đáp án: đưa nguyên văn bảng CSV thô vào prompt.
        user_prompt = (
            f"question_id: {question_id}\n"
            f"question_date: {question_date}\n"
            f"question: {question_text}\n\n"
            f"RAW_CSV:\n{self.raw_csv_text}"
        )
        est_prompt_tokens = estimate_tokens(B1_SYSTEM_PROMPT + "\n" + user_prompt)
        if est_prompt_tokens + active_cfg.max_tokens > active_cfg.context_window_tokens:
            rec = RunLogRecord(
                run_id=rid,
                question_id=question_id,
                question_date=question_date,
                pipeline_name="B1",
                model=active_cfg.model,
                model_version=active_cfg.api_version or active_cfg.model,
                temperature=active_cfg.temperature,
                seed=active_cfg.seed,
                prompt_version=active_cfg.prompt_version,
                num_llm_calls=0,
                latency_ms=0.0,
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                parse_status="not_called",
                contract_valid=False,
                sandbox_status="not_used",
                error_type="context_window_exceeded",
                error_message=(
                    f"Estimated prompt+output tokens ({est_prompt_tokens + active_cfg.max_tokens}) "
                    f"exceeds context_window_tokens ({active_cfg.context_window_tokens})"
                ),
            )
            if self.logger is not None:
                self.logger.write(rec)
            return PilotRunResult(
                output=None,
                validation_errors=(rec.error_message,),
                log_record=rec,
            )

        resp = self.client.generate(B1_SYSTEM_PROMPT, user_prompt, active_cfg)
        try:
            payload = extract_json_object(resp.text)
        except Exception as exc:
            rec = RunLogRecord(
                run_id=rid,
                question_id=question_id,
                question_date=question_date,
                pipeline_name="B1",
                model=active_cfg.model,
                model_version=resp.model_version,
                temperature=active_cfg.temperature,
                seed=active_cfg.seed,
                prompt_version=active_cfg.prompt_version,
                num_llm_calls=1,
                latency_ms=resp.latency_ms,
                prompt_tokens=resp.prompt_tokens,
                completion_tokens=resp.completion_tokens,
                total_tokens=resp.total_tokens,
                parse_status="parse_error",
                contract_valid=False,
                error_type="json_parse_error",
                error_message=str(exc),
                raw_response=resp.text,
            )
            if self.logger is not None:
                self.logger.write(rec)
            return PilotRunResult(output=None, validation_errors=(str(exc),), log_record=rec)

        payload.setdefault("contract_version", CONTRACT_VERSION)
        payload.setdefault("question_id", question_id)
        payload.setdefault("question_date", question_date)
        payload.setdefault("pipeline", "B1")
        payload["execution_meta"] = ExecutionMeta(
            model=active_cfg.model,
            model_version=resp.model_version,
            seed=active_cfg.seed,
            temperature=active_cfg.temperature,
            num_llm_calls=1,
            latency_ms=resp.latency_ms,
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
        ).to_dict()
        errs = validate_output_contract(payload)
        out_obj = PipelineOutput.from_dict(payload) if not errs else None
        rec = RunLogRecord(
            run_id=rid,
            question_id=question_id,
            question_date=question_date,
            pipeline_name="B1",
            model=active_cfg.model,
            model_version=resp.model_version,
            temperature=active_cfg.temperature,
            seed=active_cfg.seed,
            prompt_version=active_cfg.prompt_version,
            num_llm_calls=1,
            latency_ms=resp.latency_ms,
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
            parse_status="ok",
            contract_valid=(len(errs) == 0),
            output_status=out_obj.status.value if out_obj else None,
            error_type=None if not errs else "contract_validation_error",
            error_message="; ".join(errs),
            raw_response=resp.text,
        )
        if self.logger is not None:
            self.logger.write(rec)
        return PilotRunResult(output=out_obj, validation_errors=tuple(errs), log_record=rec)


SQL_SCHEMA_PROMPT = """
BẢNG SQL CHỈ ĐỌC:
1. fact_financials(ticker TEXT, fiscal_year INTEGER, fiscal_quarter INTEGER, period_type TEXT,
   item_code TEXT, item_type TEXT, value REAL, unit TEXT, scope TEXT, as_of_date TEXT,
   report_version INTEGER, source_ref TEXT, is_restated INTEGER, derived_from TEXT)
2. companies(ticker TEXT, "group" TEXT, scope TEXT, name TEXT)

Chỉ trả về JSON object có dạng:
- Nếu cần truy vấn SQL: {"sql": "SELECT ... FROM fact_financials ...", "metric": "...", "answer_type": "single|table", "ticker": "...", "period": "...", "unit": "VND|ratio|times|pp"}
- Nếu cần từ chối/hỏi lại theo quy tắc nghiệp vụ: Output Contract v0.1 action JSON (`status`, `answer_type`, `metric`, ...).
""".strip()


class MethodDPipeline:
    """Thí nghiệm phụ D: LLM sinh SQL chỉ đọc trên DuckDB (nếu có) hoặc SQLite in-memory/read-only."""

    def __init__(
        self,
        config: LLMConfig,
        client: LLMClient,
        *,
        facts_df: pd.DataFrame,
        companies_df: pd.DataFrame,
        duckdb_path: str | Path | None = None,
        logger: RunLogger | None = None,
    ) -> None:
        self.config = config
        self.client = client
        self.pipeline_name = "D"
        self.duckdb_path = Path(duckdb_path) if duckdb_path else None
        self.logger = logger

        self._facts = (
            to_fact_store_facts(facts_df)
            if "consolidation_scope" in facts_df.columns
            else facts_df.copy()
        )
        self._companies = (
            to_fact_store_companies(companies_df)
            if ("group" not in companies_df.columns and "entity_group" in companies_df.columns)
            else companies_df.copy()
        )
        self._facts = self._facts.assign(as_of_date=self._facts["as_of_date"].astype(str))

    def _execute_sql(self, sql: str) -> list[dict[str, Any]]:
        if self.duckdb_path is not None:
            try:
                import duckdb  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError("duckdb package is required when duckdb_path is specified") from exc
            con = duckdb.connect(str(self.duckdb_path), read_only=True)
            try:
                rel = con.execute(sql)
                cols = [d[0] for d in rel.description]
                return [dict(zip(cols, row)) for row in rel.fetchall()]
            finally:
                con.close()

        # Fallback: SQLite in-memory chỉ nạp dữ liệu sạch và bật PRAGMA query_only=ON trước khi chạy SQL.
        con = sqlite3.connect(":memory:")
        try:
            self._facts.to_sql("fact_financials", con, index=False, if_exists="replace")
            self._companies.to_sql("companies", con, index=False, if_exists="replace")
            con.execute("PRAGMA query_only = ON;")
            con.row_factory = sqlite3.Row
            cur = con.execute(sql)
            return [dict(row) for row in cur.fetchall()]
        finally:
            con.close()

    def run_question(
        self,
        question_id: str,
        question_text: str,
        *,
        question_date: str | None = None,
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
    ) -> PilotRunResult:
        rid = run_id or uuid.uuid4().hex[:12]
        active_cfg = replace(
            self.config,
            seed=seed_override if seed_override is not None else self.config.seed,
            max_repair_calls=(
                max_repair_calls_override
                if max_repair_calls_override is not None
                else self.config.max_repair_calls
            ),
            response_format=(
                self.config.response_format
                if self.config.response_format is not None
                else {"type": "json_schema", "json_schema": {"name": "method_d_response", "schema": sql_or_contract_response_schema()}}
            ),
        )
        base_prompt = (
            f"question_id: {question_id}\n"
            f"question_date: {question_date}\n"
            f"question: {question_text}"
        )
        current_prompt = base_prompt
        num_calls = 0
        p_tok = c_tok = t_tok = 0
        lat_ms = 0.0
        model_ver = active_cfg.api_version or active_cfg.model
        transcript: list[str] = []
        last_err_type = "unknown_error"
        last_errs: tuple[str, ...] = ()
        last_parse = "ok"

        for _ in range(1 + max(0, active_cfg.max_repair_calls)):
            resp = self.client.generate(SQL_SCHEMA_PROMPT, current_prompt, active_cfg)
            num_calls += 1
            p_tok += resp.prompt_tokens
            c_tok += resp.completion_tokens
            t_tok += resp.total_tokens
            lat_ms = round(lat_ms + resp.latency_ms, 2)
            model_ver = resp.model_version
            transcript.append(resp.text)

            try:
                payload = extract_json_object(resp.text)
            except Exception as exc:
                last_parse = "parse_error"
                last_err_type = "json_parse_error"
                last_errs = (str(exc),)
                current_prompt = f"{base_prompt}\n\n[LỖI JSON]: {exc}"
                continue

            sql = payload.pop("sql", None)
            if sql is not None:
                sql_err = validate_readonly_sql(str(sql))
                if sql_err is not None:
                    last_err_type = "security_violation"
                    last_errs = (sql_err,)
                    current_prompt = f"{base_prompt}\n\n[LỖI SQL]: {sql_err}"
                    continue
                try:
                    rows = self._execute_sql(str(sql))
                except Exception as exc:
                    last_err_type = "sql_execution_error"
                    last_errs = (str(exc),)
                    current_prompt = f"{base_prompt}\n\n[LỖI THỰC THI SQL]: {exc}"
                    continue

                if payload.get("answer_type") == "table":
                    payload.setdefault("status", "ok" if rows else "empty_valid")
                    payload["rows"] = rows
                else:
                    if not rows:
                        payload.setdefault("status", "missing_data")
                        payload["answer_type"] = "action"
                        payload.setdefault("message", "SQL query returned 0 rows.")
                    else:
                        first_row = rows[0]
                        val = first_row.get("value")
                        if val is None and len(first_row) == 1:
                            val = next(iter(first_row.values()))
                        payload.setdefault("status", "ok")
                        payload.setdefault("answer_type", "single")
                        payload["value"] = float(val) if val is not None else None

            payload.setdefault("contract_version", CONTRACT_VERSION)
            payload.setdefault("question_id", question_id)
            payload.setdefault("question_date", question_date)
            payload.setdefault("pipeline", "D")
            payload["execution_meta"] = ExecutionMeta(
                model=active_cfg.model,
                model_version=model_ver,
                seed=active_cfg.seed,
                temperature=active_cfg.temperature,
                num_llm_calls=num_calls,
                latency_ms=lat_ms,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                total_tokens=t_tok,
            ).to_dict()

            errs = validate_output_contract(payload)
            if not errs:
                out_obj = PipelineOutput.from_dict(payload)
                rec = self._log(rid, question_id, question_date, active_cfg, model_ver, num_calls, lat_ms, p_tok, c_tok, t_tok, "ok", True, out_obj.status.value, None, "", transcript)
                return PilotRunResult(output=out_obj, validation_errors=(), log_record=rec)

            last_err_type = "contract_validation_error"
            last_errs = tuple(errs)
            current_prompt = f"{base_prompt}\n\n[LỖI CONTRACT]: {'; '.join(errs)}"

        rec = self._log(rid, question_id, question_date, active_cfg, model_ver, num_calls, lat_ms, p_tok, c_tok, t_tok, last_parse, False, None, last_err_type, "; ".join(last_errs), transcript)
        return PilotRunResult(output=None, validation_errors=last_errs, log_record=rec)

    def _log(
        self,
        rid: str,
        qid: str,
        qdate: str | None,
        cfg: LLMConfig,
        model_ver: str,
        calls: int,
        lat: float,
        pt: int,
        ct: int,
        tt: int,
        parse_status: str,
        valid: bool,
        out_status: str | None,
        err_type: str | None,
        err_msg: str,
        transcript: list[str],
    ) -> RunLogRecord:
        raw_text = transcript[0] if len(transcript) == 1 else json.dumps(transcript, ensure_ascii=False)
        rec = RunLogRecord(
            run_id=rid,
            question_id=qid,
            question_date=qdate,
            pipeline_name="D",
            model=cfg.model,
            model_version=model_ver,
            temperature=cfg.temperature,
            seed=cfg.seed,
            prompt_version=cfg.prompt_version,
            num_llm_calls=calls,
            latency_ms=lat,
            prompt_tokens=pt,
            completion_tokens=ct,
            total_tokens=tt,
            parse_status=parse_status,
            contract_valid=valid,
            sandbox_status="not_used",
            output_status=out_status,
            error_type=err_type,
            error_message=err_msg,
            raw_response=raw_text,
        )
        if self.logger is not None:
            self.logger.write(rec)
        return rec


def build_duckdb_from_facts(
    facts_df: pd.DataFrame,
    companies_df: pd.DataFrame,
    out_path: str | Path,
) -> Path:
    """Nạp Snapshot ``fact_financials`` + ``companies`` vào file DuckDB cho thí nghiệm D."""
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError("duckdb package is required to build a .duckdb file") from exc

    norm_facts = (
        to_fact_store_facts(facts_df)
        if "consolidation_scope" in facts_df.columns
        else facts_df.copy()
    )
    norm_companies = (
        to_fact_store_companies(companies_df)
        if ("group" not in companies_df.columns and "entity_group" in companies_df.columns)
        else companies_df.copy()
    )
    norm_facts = norm_facts.assign(as_of_date=norm_facts["as_of_date"].astype(str))

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    con = duckdb.connect(str(dest))
    try:
        con.register("v_facts", norm_facts)
        con.register("v_companies", norm_companies)
        con.execute("CREATE TABLE fact_financials AS SELECT * FROM v_facts")
        con.execute("CREATE TABLE companies AS SELECT * FROM v_companies")
    finally:
        con.close()
    return dest
