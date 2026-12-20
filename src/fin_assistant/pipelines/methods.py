"""Cài đặt Phương pháp A và Phương pháp B cho Giai đoạn 2 (TV3).

- **Phương pháp A:** LLM sinh code Pandas trực tiếp trên bảng wide ``df``; đầu vào prompt chỉ gồm
  mô tả schema, công thức bằng văn bản và các ví dụ few-shot giả lập (không dùng Semantic Layer).
- **Phương pháp B:** LLM sinh code Pandas kết hợp gọi thư viện Semantic Layer của TV2
  (``get_metric``, ``get_metric_multi``, ``rank``, ``screen``) chạy cô lập trong Sandbox v1.0.
Cả hai phương pháp dùng chung ``LLMConfig`` (model, seed, temperature), ``RunLogger`` và
``Output Contract v0.1``.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, replace
from typing import Any

import pandas as pd

from fin_assistant.etl.semantic_adapter import (
    build_fact_store,
    to_fact_store_companies,
    to_fact_store_facts,
)
from fin_assistant.pipelines.adapters import normalize_metric_for_eval, normalize_period_label
from fin_assistant.pipelines.config import LLMConfig
from fin_assistant.pipelines.contract import (
    CONTRACT_VERSION,
    AnswerType,
    ExecutionMeta,
    PipelineOutput,
    Status,
    python_code_or_contract_response_schema,
    validate_output_contract,
)
from fin_assistant.pipelines.llm_client import LLMClient
from fin_assistant.pipelines.logging import RunLogger, RunLogRecord
from fin_assistant.pipelines.runner import PilotRunResult, extract_json_object
from fin_assistant.pipelines.sandbox import SandboxConfig, SandboxExecutor
from fin_assistant.pipelines.wide_table import (
    WIDE_SCHEMA_AND_FORMULAS_TEXT,
    build_wide_table,
    normalize_wide_dataframe,
)
from fin_assistant.semantic.catalog import METRICS
from fin_assistant.semantic.result import MetricResult, MultiResult


METHOD_A_SYSTEM_PROMPT = (
    "Bạn là hệ thống Phương pháp A phân tích dữ liệu tài chính VN30 bằng Python/Pandas.\n"
    "Chỉ trả về duy nhất một JSON object hợp lệ.\n"
    "Cách 1 (tính toán trên bảng wide `df` đã nạp sẵn trong sandbox):\n"
    "  Trả JSON gồm `python_code` (gán biến `result` là dict tuân theo Output Contract v0.1).\n"
    "Cách 2 (câu hỏi mơ hồ / không áp dụng / cần làm rõ ngay):\n"
    "  Trả trực tiếp JSON tuân theo Output Contract v0.1 (`status`, `answer_type`, `metric`, ...).\n"
    "Tuyệt đối không tự bịa số liệu, không import os/sys/subprocess/open/network.\n\n"
    + WIDE_SCHEMA_AND_FORMULAS_TEXT
    + "\n\nVÍ DỤ MẪU GIẢ LẬP (KHUNG THIẾT KẾ):\n"
    "Ví dụ 1 (tính YoY trên bảng wide giả lập SYN_A):\n"
    '{"python_code": "sub = df[(df[\'ticker\']==\'SYN_A\') & (df[\'period_type\']==\'Q\')]\\n'
    "v24 = sub.loc[sub['period']=='2024Q4', 'net_revenue'].iloc[0]\\n"
    "v23 = sub.loc[sub['period']=='2023Q4', 'net_revenue'].iloc[0]\\n"
    "result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_revenue_yoy', "
    "'ticker': 'SYN_A', 'period': '2024Q4', 'value': float((v24 - v23) / v23), 'unit': 'ratio'}\"} \n"
    "Ví dụ 2 (ngân hàng hỏi doanh thu thuần SYN_BANK):\n"
    '{"status": "needs_clarification", "answer_type": "action", "metric": "net_revenue", '
    '"ticker": "SYN_BANK", "period": "FY2024", '
    '"candidates": ["net_interest_income", "total_operating_income"], '
    '"warnings": [{"code": "bank_no_net_revenue", "message": "SYN_BANK là ngân hàng, không có doanh thu thuần.", '
    '"ticker": "SYN_BANK", "period": "FY2024", "item_code": "IS.NET_REVENUE", "severity": "warning"}]}\n'
    "Ví dụ 3 (ROE TTM cổ đông mẹ trên bảng wide giả lập SYN_A, kiểm tra vốn chủ âm):\n"
    '{"python_code": "q_flows = df[(df[\'ticker\']==\'SYN_A\') & (df[\'period\'].isin([\'2024Q1\',\'2024Q2\',\'2024Q3\',\'2024Q4\']))]\\n'
    "eq0 = df.loc[(df['ticker']=='SYN_A') & (df['period']=='2023Q4'), 'equity_parent'].iloc[0]\\n"
    "eq1 = df.loc[(df['ticker']=='SYN_A') & (df['period']=='2024Q4'), 'equity_parent'].iloc[0]\\n"
    "if eq0 <= 0 or eq1 <= 0:\\n"
    "    result = {'status': 'not_meaningful', 'answer_type': 'action', 'metric': 'roe_ttm', 'ticker': 'SYN_A', "
    "'period': 'TTM@2024-12-31', 'warnings': [{'code': 'negative_equity', 'message': 'VCSH <= 0', "
    "'ticker': 'SYN_A', 'period': '2024-12-31', 'item_code': 'BS.EQUITY_PARENT', 'severity': 'warning'}]}\\n"
    "else:\\n"
    "    roe = float(q_flows['npat_parent'].sum() / ((eq0 + eq1) / 2.0))\\n"
    "    result = {'status': 'ok', 'answer_type': 'single', 'metric': 'roe_ttm', 'ticker': 'SYN_A', "
    "'period': 'TTM@2024-12-31', 'value': roe, 'unit': 'ratio'}\"}\n"
    "Ví dụ 4 (chênh lệch điểm % vs % tăng trưởng trên bảng wide giả lập SYN_B):\n"
    '{"python_code": "m24 = 0.25\\nm23 = 0.20\\n'
    "result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_margin_yoy_pp', 'ticker': 'SYN_B', "
    "'period': 'FY2024', 'value': float(m24 - m23), 'unit': 'pp'}\"}\n"
    "Ví dụ 5 (lọc ngưỡng trả 0 dòng hợp lệ):\n"
    '{"python_code": "sub = df[(df[\'period\']==\'2024Q4\') & (df[\'net_revenue\'] > 1e16)]\\n'
    "if sub.empty:\\n"
    "    result = {'status': 'empty_valid', 'answer_type': 'table', 'metric': 'net_revenue', 'rows': []}\\n"
    "else:\\n"
    "    result = {'status': 'ok', 'answer_type': 'table', 'metric': 'net_revenue', 'rows': []}\"}"
)


_SEMANTIC_METRICS_LIST = ", ".join(sorted(METRICS.keys()))

METHOD_B_SYSTEM_PROMPT = (
    "Bạn là hệ thống Phương pháp B phân tích dữ liệu tài chính VN30 bằng Python/Pandas kết hợp Semantic Layer.\n"
    "Trong sandbox đã tiêm sẵn các hàm chỉ đọc:\n"
    "- get_metric(metric, ticker, period='latest', *, transform=None, as_of=...)\n"
    "- get_metric_multi(metric, tickers, period='latest', *, transform=None, as_of=...)\n"
    "- rank(metric, tickers, period='latest', *, transform=None, order='desc', top_n=None, as_of=...)\n"
    "- screen(metric, tickers, op, threshold, period='latest', *, transform=None, as_of=...)\n"
    "- to_dict(obj): chuyển MetricResult / MultiResult sang dict.\n"
    f"Danh sách metric hỗ trợ: {_SEMANTIC_METRICS_LIST}.\n"
    "Lưu ý quy ước: 'ROE' không nêu cơ sở dùng `roe_ttm` (cổ đông mẹ); chỉ dùng `roe_total` khi câu hỏi nêu rõ tổng LNST/tổng VCSH.\n"
    "transform hợp lệ: None, 'yoy', 'qoq', 'ytd', 'ttm', 'ytd_yoy', 'yoy_pp', 'qoq_pp', 'yoy_delta'.\n"
    "Chỉ trả về duy nhất một JSON object có khóa `python_code` (gán `result = to_dict(...)`) "
    "hoặc trả trực tiếp JSON Output Contract v0.1 khi câu hỏi cần hỏi làm rõ không qua hàm.\n\n"
    "VÍ DỤ MẪU GIẢ LẬP (KHUNG THIẾT KẾ):\n"
    "Ví dụ 1 (tăng trưởng doanh thu quý YoY của SYN_A):\n"
    '{"python_code": "res = get_metric(\'net_revenue\', \'SYN_A\', \'2024Q4\', transform=\'yoy\')\\nresult = to_dict(res)"}\n'
    "Ví dụ 2 (ROE TTM cổ đông mẹ của SYN_A):\n"
    '{"python_code": "res = get_metric(\'roe_ttm\', \'SYN_A\', \'2024Q4\')\\nresult = to_dict(res)"}\n'
    "Ví dụ 3 (biên lợi nhuận gộp cả năm & chênh lệch điểm % YoY):\n"
    '{"python_code": "res = get_metric(\'gross_margin\', \'SYN_A\', \'2024Q4\', transform=\'ytd_yoy_pp\')\\nresult = to_dict(res)"}\n'
    "Ví dụ 4 (xếp hạng top 1):\n"
    '{"python_code": "res = rank(\'net_revenue\', [\'SYN_A\', \'SYN_B\'], \'2024Q4\', top_n=1)\\nresult = to_dict(res)", '
    '"unwrap_single_rank": true}\n'
    "Ví dụ 5 (câu hỏi mơ hồ kỳ hoặc đơn vị):\n"
    '{"status": "needs_clarification", "answer_type": "action", "metric": "net_revenue", '
    '"ticker": "SYN_A", "candidates": ["2024Q4", "FY2024"], "message": "Vui lòng chọn kỳ quý 4 hay cả năm 2024."}'
)


def _normalize_semantic_payload(
    raw: dict[str, Any],
    *,
    question_id: str,
    question_date: str | None,
    pipeline_name: str,
    unwrap_single_rank: bool = False,
) -> dict[str, Any]:
    """Chuẩn hóa dict trả về từ ``MetricResult.to_dict()`` / ``MultiResult.to_dict()`` sang Output Contract."""
    payload = dict(raw)
    payload.setdefault("contract_version", CONTRACT_VERSION)
    payload.setdefault("question_id", question_id)
    payload.setdefault("question_date", question_date)
    payload.setdefault("pipeline", pipeline_name)

    raw_status = payload.get("status")
    try:
        status = Status(raw_status)
    except ValueError:
        return payload

    if "rows" in payload:
        raw_rows = payload.get("rows")
        if not isinstance(raw_rows, list) or not all(isinstance(r, dict) for r in raw_rows):
            return payload
        if unwrap_single_rank and status is Status.OK and len(raw_rows) == 1:
            row = dict(raw_rows[0])
            raw_m = str(row.get("metric", payload.get("metric", "")))
            row["metric"] = normalize_metric_for_eval(raw_m)
            row["period"] = normalize_period_label(row.get("period"), metric=raw_m)
            try:
                out = PipelineOutput.from_metric_dict(
                    row,
                    question_id=question_id,
                    pipeline=pipeline_name,
                    question_date=question_date,
                )
            except (KeyError, ValueError, TypeError):
                return payload
            return out.to_dict()

        raw_m = str(payload.get("metric", ""))
        norm_rows = []
        for row in raw_rows:
            r = dict(row)
            rm = str(r.get("metric", raw_m))
            r["metric"] = normalize_metric_for_eval(rm)
            r["period"] = normalize_period_label(r.get("period"), metric=rm)
            norm_rows.append(r)
        payload["metric"] = normalize_metric_for_eval(raw_m)
        payload["rows"] = norm_rows
        try:
            out = PipelineOutput.from_multi_dict(
                payload,
                question_id=question_id,
                pipeline=pipeline_name,
                question_date=question_date,
            )
        except (KeyError, ValueError, TypeError):
            return payload
        return out.to_dict()

    if "answer_type" not in payload:
        raw_m = str(payload.get("metric", ""))
        payload["metric"] = normalize_metric_for_eval(raw_m)
        payload["period"] = normalize_period_label(payload.get("period"), metric=raw_m)
        try:
            out = PipelineOutput.from_metric_dict(
                payload,
                question_id=question_id,
                pipeline=pipeline_name,
                question_date=question_date,
            )
        except (KeyError, ValueError, TypeError):
            return payload
        return out.to_dict()

    return payload


def _business_errors(payload, bank_tickers):
    """Validate scalar/table claims that can be checked from trusted metadata."""
    from ..semantic.catalog import METRICS
    errors = []
    metric = payload.get("metric", "")
    for row in [payload, *(payload.get("rows") or [])]:
        ticker = row.get("ticker") or payload.get("ticker")
        period = row.get("period") or payload.get("period")
        if row.get("status") == "ok" and ticker:
            if ticker in bank_tickers and metric == "net_revenue":
                errors.append(f"bank_no_net_revenue: {ticker}, {period}, {metric}")
            if metric in METRICS and row.get("unit") and METRICS[metric].unit != row["unit"]:
                errors.append(f"unit_mismatch: {ticker}, {period}, {metric}: expected {METRICS[metric].unit}")
        for warning in row.get("warnings") or []:
            if warning.get("code") in {"missing_input", "denominator_near_zero", "bank_no_net_revenue"}:
                if not all(warning.get(key) for key in ("ticker", "period", "item_code")):
                    errors.append(f"{warning['code']}: {ticker}, {period}, {metric}: warning needs ticker, period, item_code")
    return errors


@dataclass
class _BaseCodeGenPipeline:
    """Khung dùng chung cho Phương pháp A và Phương pháp B (cùng model/seed/log/contract)."""

    config: LLMConfig
    client: LLMClient
    pipeline_name: str
    sandbox: SandboxExecutor
    logger: RunLogger | None = None
    business_checks: bool = False

    def _call_and_execute(
        self,
        *,
        question_id: str,
        question_text: str,
        question_date: str | None,
        system_prompt: str,
        user_prompt: str,
        dataframe_records: list[dict[str, Any]] | None = None,
        semantic_facts_records: list[dict[str, Any]] | None = None,
        semantic_companies_records: list[dict[str, Any]] | None = None,
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
    ) -> PilotRunResult:
        rid = run_id or uuid.uuid4().hex[:12]
        default_rf = {
            "type": "json_schema",
            "json_schema": {
                "name": f"method_{self.pipeline_name.lower()}_response",
                "schema": python_code_or_contract_response_schema(
                    allow_unwrap_single_rank=(self.pipeline_name == "B")
                ),
            },
        }
        active_cfg = replace(
            self.config,
            seed=seed_override if seed_override is not None else self.config.seed,
            max_repair_calls=(
                max_repair_calls_override
                if max_repair_calls_override is not None
                else self.config.max_repair_calls
            ),
            response_format=(
                self.config.response_format if self.config.response_format is not None else default_rf
            ),
        )

        current_prompt = user_prompt
        num_calls = 0
        total_prompt_tok = 0
        total_comp_tok = 0
        total_tok = 0
        total_latency_ms = 0.0
        last_model_ver = active_cfg.api_version or active_cfg.model
        raw_transcript: list[str] = []

        max_attempts = 1 + max(0, active_cfg.max_repair_calls)
        last_errors: tuple[str, ...] = ()
        last_error_type = "unknown_error"
        last_parse_status = "ok"
        last_sandbox_status = "not_used"

        for attempt in range(max_attempts):
            resp = self.client.generate(system_prompt, current_prompt, active_cfg)
            num_calls += 1
            total_prompt_tok += resp.prompt_tokens
            total_comp_tok += resp.completion_tokens
            total_tok += resp.total_tokens
            total_latency_ms = round(total_latency_ms + resp.latency_ms, 2)
            last_model_ver = resp.model_version
            raw_transcript.append(resp.text)

            try:
                payload = extract_json_object(resp.text)
                last_parse_status = "ok"
            except Exception as exc:
                last_parse_status = "parse_error"
                last_error_type = "json_parse_error"
                last_errors = (f"JSON parse error: {exc}",)
                if attempt + 1 < max_attempts:
                    current_prompt = f"{user_prompt}\n\n[LỖI LƯỢT TRƯỚC]: {exc}. Hãy trả duy nhất 1 JSON hợp lệ."
                    continue
                break

            unwrap_rank = bool(payload.pop("unwrap_single_rank", False))
            python_code = payload.pop("python_code", None)
            sandbox_used = False
            sandbox_ok: bool | None = None
            last_sandbox_status = "not_used"

            if python_code is not None:
                sandbox_used = True
                sb_res = self.sandbox.execute(
                    str(python_code),
                    dataframe_records=dataframe_records,
                    semantic_facts_records=semantic_facts_records,
                    semantic_companies_records=semantic_companies_records,
                    semantic_as_of=question_date,
                )
                sandbox_ok = sb_res.ok
                last_sandbox_status = "ok" if sb_res.ok else (sb_res.error_type or "error")
                if not sb_res.ok:
                    last_error_type = sb_res.error_type or "sandbox_error"
                    last_errors = (f"Sandbox error ({last_error_type}): {sb_res.error_message}",)
                    if attempt + 1 < max_attempts:
                        current_prompt = (
                            f"{user_prompt}\n\n[LỖI SANDBOX LƯỢT TRƯỚC]: {sb_res.error_message}. "
                            "Hãy sửa python_code và trả JSON hợp lệ."
                        )
                        continue
                    break

                if isinstance(sb_res.result, dict):
                    for k, v in sb_res.result.items():
                        payload[k] = v
                elif sb_res.result is not None and payload.get("value") is None:
                    payload["value"] = sb_res.result

            payload = _normalize_semantic_payload(
                payload,
                question_id=question_id,
                question_date=question_date,
                pipeline_name=self.pipeline_name,
                unwrap_single_rank=unwrap_rank,
            )
            payload["execution_meta"] = ExecutionMeta(
                model=active_cfg.model,
                model_version=last_model_ver,
                seed=active_cfg.seed,
                temperature=active_cfg.temperature,
                num_llm_calls=num_calls,
                latency_ms=total_latency_ms,
                prompt_tokens=total_prompt_tok,
                completion_tokens=total_comp_tok,
                total_tokens=total_tok,
                sandbox_used=sandbox_used,
                sandbox_ok=sandbox_ok,
            ).to_dict()

            raw_combined = (
                raw_transcript[0]
                if len(raw_transcript) == 1
                else json.dumps(raw_transcript, ensure_ascii=False)
            )
            errs = validate_output_contract(payload)
            if self.business_checks and not errs:
                population = semantic_companies_records or dataframe_records or []
                banks = {r["ticker"] for r in population if r.get("group", r.get("entity_group")) == "bank"}
                issues = _business_errors(payload, banks)
                if issues:
                    last_error_type = "business_validation_error"
                    last_errors = tuple(issues)
                    break
            if not errs:
                output_obj = PipelineOutput.from_dict(payload)
                rec = RunLogRecord(
                    run_id=rid,
                    question_id=question_id,
                    question_date=question_date,
                    pipeline_name=self.pipeline_name,
                    model=active_cfg.model,
                    model_version=last_model_ver,
                    temperature=active_cfg.temperature,
                    seed=active_cfg.seed,
                    prompt_version=active_cfg.prompt_version,
                    num_llm_calls=num_calls,
                    latency_ms=total_latency_ms,
                    prompt_tokens=total_prompt_tok,
                    completion_tokens=total_comp_tok,
                    total_tokens=total_tok,
                    parse_status="ok",
                    contract_valid=True,
                    sandbox_status=last_sandbox_status,
                    output_status=output_obj.status.value,
                    raw_response=raw_combined,
                )
                self._write_log(rec)
                return PilotRunResult(output=output_obj, validation_errors=(), log_record=rec)

            last_error_type = "contract_validation_error"
            last_errors = tuple(errs)
            if attempt + 1 < max_attempts:
                current_prompt = (
                    f"{user_prompt}\n\n[LỖI CONTRACT LƯỢT TRƯỚC]: {'; '.join(errs)}. "
                    "Hãy sửa lại đúng Output Contract v0.1."
                )

        raw_combined = (
            raw_transcript[0]
            if len(raw_transcript) == 1
            else json.dumps(raw_transcript, ensure_ascii=False)
        )
        rec = RunLogRecord(
            run_id=rid,
            question_id=question_id,
            question_date=question_date,
            pipeline_name=self.pipeline_name,
            model=active_cfg.model,
            model_version=last_model_ver,
            temperature=active_cfg.temperature,
            seed=active_cfg.seed,
            prompt_version=active_cfg.prompt_version,
            num_llm_calls=num_calls,
            latency_ms=total_latency_ms,
            prompt_tokens=total_prompt_tok,
            completion_tokens=total_comp_tok,
            total_tokens=total_tok,
            parse_status=last_parse_status,
            contract_valid=False,
            sandbox_status=last_sandbox_status,
            error_type=last_error_type,
            error_message="; ".join(last_errors),
            raw_response=raw_combined,
        )
        self._write_log(rec)
        return PilotRunResult(output=None, validation_errors=last_errors, log_record=rec)

    def _write_log(self, rec: RunLogRecord) -> None:
        if self.logger is not None:
            self.logger.write(rec)


class MethodAPipeline(_BaseCodeGenPipeline):
    """Phương pháp A: LLM sinh code Pandas trực tiếp trên bảng wide chuẩn hóa."""

    def __init__(
        self,
        config: LLMConfig,
        client: LLMClient,
        *,
        facts_df: pd.DataFrame | None = None,
        companies_df: pd.DataFrame | None = None,
        wide_df: pd.DataFrame | None = None,
        sandbox_config: SandboxConfig | None = None,
        logger: RunLogger | None = None,
        business_checks: bool = False,
    ) -> None:
        sb_cfg = sandbox_config or SandboxConfig(timeout_sec=10.0, enable_semantic=False)
        if sb_cfg.enable_semantic:
            raise ValueError("Method A must not enable Semantic Layer in sandbox")
        super().__init__(
            config=config,
            client=client,
            pipeline_name="A",
            sandbox=SandboxExecutor(sb_cfg),
            logger=logger, business_checks=business_checks,
        )
        self._facts_df = facts_df
        self._companies_df = companies_df
        self._wide_df = wide_df

    def run_question(
        self,
        question_id: str,
        question_text: str,
        *,
        question_date: str | None = None,
        wide_records_override: list[dict[str, Any]] | None = None,
        extra_context: str = "",
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
    ) -> PilotRunResult:
        if wide_records_override is not None:
            df_records = wide_records_override
        elif self._wide_df is not None:
            wdf = normalize_wide_dataframe(self._wide_df, as_of=question_date)
            df_records = wdf.to_dict("records")
        elif self._facts_df is not None and self._companies_df is not None:
            wdf = build_wide_table(self._facts_df, self._companies_df, as_of=question_date)
            df_records = wdf.to_dict("records")
        else:
            df_records = []

        tickers_avail = sorted({str(r["ticker"]) for r in df_records if "ticker" in r})
        user_prompt = (
            f"question_id: {question_id}\n"
            f"question_date: {question_date}\n"
            f"available_tickers: {tickers_avail}\n"
            f"question: {question_text}"
        )
        if extra_context.strip():
            user_prompt += f"\ninputs_context:\n{extra_context.strip()}"

        return self._call_and_execute(
            question_id=question_id,
            question_text=question_text,
            question_date=question_date,
            system_prompt=METHOD_A_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            dataframe_records=df_records,
            run_id=run_id,
            seed_override=seed_override,
            max_repair_calls_override=max_repair_calls_override,
        )

    def run_batch(self, questions: list[dict[str, Any]]) -> list[PilotRunResult]:
        return [
            self.run_question(
                question_id=str(q.get("question_id") or q["id"]),
                question_text=str(q["question"]),
                question_date=q.get("question_date"),
                wide_records_override=q.get("wide_records"),
                extra_context=str(q.get("extra_context", "")),
            )
            for q in questions
        ]


class MethodBPipeline(_BaseCodeGenPipeline):
    """Phương pháp B: LLM sinh code Pandas kết hợp gọi hàm Semantic Layer (TV2)."""

    def __init__(
        self,
        config: LLMConfig,
        client: LLMClient,
        *,
        facts_df: pd.DataFrame,
        companies_df: pd.DataFrame,
        sandbox_config: SandboxConfig | None = None,
        logger: RunLogger | None = None,
        business_checks: bool = False,
    ) -> None:
        base_cfg = sandbox_config or SandboxConfig(timeout_sec=10.0, enable_semantic=True)
        if not base_cfg.enable_semantic:
            base_cfg = SandboxConfig(
                timeout_sec=base_cfg.timeout_sec,
                max_memory_mb=base_cfg.max_memory_mb,
                max_cpu_sec=base_cfg.max_cpu_sec,
                allowed_read_dirs=base_cfg.allowed_read_dirs,
                enable_semantic=True,
            )
        super().__init__(
            config=config,
            client=client,
            pipeline_name="B",
            sandbox=SandboxExecutor(base_cfg),
            logger=logger, business_checks=business_checks,
        )
        if "consolidation_scope" in facts_df.columns:
            self._facts_tv2 = to_fact_store_facts(facts_df)
        else:
            self._facts_tv2 = facts_df.copy()
        if "group" not in companies_df.columns and "entity_group" in companies_df.columns:
            self._companies_tv2 = to_fact_store_companies(companies_df)
        else:
            self._companies_tv2 = companies_df.copy()

    def run_question(
        self,
        question_id: str,
        question_text: str,
        *,
        question_date: str | None = None,
        facts_override: pd.DataFrame | None = None,
        companies_override: pd.DataFrame | None = None,
        extra_context: str = "",
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
    ) -> PilotRunResult:
        fdf = facts_override if facts_override is not None else self._facts_tv2
        cdf = companies_override if companies_override is not None else self._companies_tv2
        if "consolidation_scope" in fdf.columns:
            fdf = to_fact_store_facts(fdf)
        if "group" not in cdf.columns and "entity_group" in cdf.columns:
            cdf = to_fact_store_companies(cdf)

        facts_records = fdf.assign(as_of_date=fdf["as_of_date"].astype(str)).to_dict("records")
        companies_records = cdf.to_dict("records")
        tickers_avail = sorted({str(r["ticker"]) for r in companies_records})

        user_prompt = (
            f"question_id: {question_id}\n"
            f"question_date: {question_date}\n"
            f"available_tickers: {tickers_avail}\n"
            f"question: {question_text}"
        )
        if extra_context.strip():
            user_prompt += f"\ninputs_context:\n{extra_context.strip()}"

        return self._call_and_execute(
            question_id=question_id,
            question_text=question_text,
            question_date=question_date,
            system_prompt=METHOD_B_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            semantic_facts_records=facts_records,
            semantic_companies_records=companies_records,
            run_id=run_id,
            seed_override=seed_override,
            max_repair_calls_override=max_repair_calls_override,
        )

    def run_batch(self, questions: list[dict[str, Any]]) -> list[PilotRunResult]:
        return [
            self.run_question(
                question_id=str(q.get("question_id") or q["id"]),
                question_text=str(q["question"]),
                question_date=q.get("question_date"),
                extra_context=str(q.get("extra_context", "")),
            )
            for q in questions
        ]


# Phương pháp C do TV2 cài đặt trong ``fin_assistant.method_c`` (ngôn ngữ ``c-query-1.0``, bộ thực thi dùng
# chung thư viện chỉ số với B). Re-export lười để tránh vòng import b0.output ↔ pipelines.
def __getattr__(name: str) -> Any:
    if name == "MethodCPipeline":
        from fin_assistant.method_c.pipeline import MethodCPipeline

        return MethodCPipeline
    if name == "METHOD_C_SYSTEM_PROMPT":
        from fin_assistant.method_c.prompt import SYSTEM_PROMPT

        return SYSTEM_PROMPT
    raise AttributeError(name)
