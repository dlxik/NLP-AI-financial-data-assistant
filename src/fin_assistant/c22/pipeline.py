"""Pipeline ``MethodC22`` / ``MethodC22Pipeline`` cho thử nghiệm GĐ4 (tách khỏi bản khóa GĐ3)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, replace
from typing import Any

from ..method_c.language import CLanguageError
from ..pipelines.config import LLMConfig
from ..pipelines.contract import ExecutionMeta, PipelineOutput, validate_output_contract
from ..pipelines.llm_client import LLMClient
from ..pipelines.logging import RunLogger, RunLogRecord
from ..pipelines.runner import PilotRunResult, extract_json_object
from ..semantic.rules import RuleConfig
from ..semantic.store import FactStore
from .executor import execute_plan
from .prompt import (
    C22_FRESH_REPAIR_TEMPLATE,
    C22_PROMPT_SHA256,
    C22_PROMPT_VERSION,
    C22_REPAIR_TEMPLATE,
    C22_SYSTEM_PROMPT,
    build_user_prompt,
)
from .schema import C22_LANGUAGE_VERSION, C22Response, c22_response_json_schema, parse_c22_response
from .verifier import SOFT_VERIFIER_CODES, verify_c22_response


_SURGICAL_VERIFIER_CODES: frozenset[str] = frozenset(
    {
        "metric_confusion",
        "ownership_scope_conflict",
        "clarify_period_mismatch",
        "unit_mismatch",
        "subtraction_direction_mismatch",
        "division_direction_mismatch",
    }
)


def _compact_prev_json(obj: Any, raw_text: str, limit: int = 4000) -> str:
    """Rút gọn JSON/văn bản lượt trước để repair sửa đúng chỗ lỗi."""
    text = json.dumps(obj, ensure_ascii=False) if obj is not None else raw_text.strip()
    return text if len(text) <= limit else text[:limit] + "...(truncated)"


def _norm_raw(obj: Any, raw_text: str) -> str:
    if obj is not None:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True)
    return " ".join(raw_text.split())


def _is_repeating(cur_norm: str, prev_norm: str | None) -> bool:
    return prev_norm is not None and cur_norm == prev_norm


def _build_repair_prompt(
    *,
    base: str,
    attempt_idx: int,
    stage: str,
    category: str,
    error: Any,
    prev_obj: Any,
    raw_text: str,
    prev_norm: str | None,
    prev_category: str | None,
) -> tuple[str, str]:
    """Chọn chiến lược repair thông minh: sửa cục bộ cho lỗi ngữ nghĩa, lập mới cho lỗi cấu trúc/lặp lỗi."""
    cur_norm = _norm_raw(prev_obj, raw_text)
    repeating = attempt_idx >= 1 and (_is_repeating(cur_norm, prev_norm) or category == prev_category)
    use_surgical = (
        not repeating
        and (
            (stage == "verifier" and category in _SURGICAL_VERIFIER_CODES)
            or (stage == "plan_parse" and category == "period_outside_language")
        )
    )
    if use_surgical:
        prompt = C22_REPAIR_TEMPLATE.format(
            base=base,
            previous_json=_compact_prev_json(prev_obj, raw_text),
            stage=stage,
            category=category,
            error=error,
            language=C22_LANGUAGE_VERSION,
        )
    else:
        err_text = str(error)
        if repeating:
            err_text = (
                "Lượt trước vẫn lặp lại lỗi cũ — HÃY LẬP LẠI KẾ HOẠCH MỚI HOÀN TOÀN từ đầu "
                "(không chép lại JSON hỏng). " + err_text
            )
        prompt = C22_FRESH_REPAIR_TEMPLATE.format(
            base=base,
            stage=stage,
            category=category,
            error=err_text,
            language=C22_LANGUAGE_VERSION,
        )
    return prompt, cur_norm


@dataclass
class _Usage:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    model_version: str = ""

    def add(self, resp: Any) -> None:
        self.calls += 1
        self.prompt_tokens += resp.prompt_tokens
        self.completion_tokens += resp.completion_tokens
        self.total_tokens += resp.total_tokens
        self.latency_ms = round(self.latency_ms + resp.latency_ms, 2)
        self.model_version = resp.model_version


class MethodC22:
    """Pipeline C2.2: LLM phân rã + lập kế hoạch con → kiểm tra → bộ thực thi Semantic Layer."""

    pipeline_name = "C2.2"

    def __init__(
        self,
        config: LLMConfig,
        client: LLMClient,
        store: FactStore,
        *,
        rules: RuleConfig | None = None,
        logger: RunLogger | None = None,
        system_prompt: str | None = None,
        use_json_schema: bool = True,
    ) -> None:
        self.config = config
        self.client = client
        self.store = store
        self.rules = rules
        self.logger = logger
        self.system_prompt = system_prompt or C22_SYSTEM_PROMPT
        self.use_json_schema = use_json_schema

    def run_question(
        self,
        question_id: str,
        question_text: str,
        *,
        question_date: str | None = None,
        run_id: str | None = None,
        seed_override: int | None = None,
        max_repair_calls_override: int | None = None,
        store: FactStore | None = None,
    ) -> PilotRunResult:
        active_store = store or self.store
        if self.use_json_schema:
            default_rf: dict[str, Any] = {
                "type": "json_schema",
                "json_schema": {"name": "c_query_2_2", "schema": c22_response_json_schema()},
            }
        else:
            default_rf = {"type": "json_object"}

        cfg = replace(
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
        rid = run_id or uuid.uuid4().hex[:12]
        known_tickers = active_store.tickers()
        known_set = set(known_tickers)
        base = build_user_prompt(question_text, question_date, known_tickers)
        prompt = base
        usage = _Usage(model_version=cfg.api_version or cfg.model)
        transcript: list[str] = []
        attempts: list[dict[str, Any]] = []
        soft_warnings_accepted: list[dict[str, Any]] = []
        reminded_soft_codes: set[str] = set()
        err_type, err_msg, parse_status = "unknown_error", "", "ok"
        prev_norm: str | None = None
        prev_category: str | None = None
        max_attempts = 1 + max(0, cfg.max_repair_calls)

        for attempt_idx in range(max_attempts):
            resp = self.client.generate(self.system_prompt, prompt, cfg)
            usage.add(resp)
            transcript.append(resp.text)

            try:
                raw = extract_json_object(resp.text)
                parse_status = "ok"
            except Exception as exc:  # noqa: BLE001 - mọi lỗi đọc JSON đều tính vào lỗi định dạng
                parse_status = "parse_error"
                err_type = "json_parse_error"
                err_msg = f"JSON không đọc được: {exc}"
                attempts.append({"attempt": attempt_idx + 1, "stage": "json_parse", "error_type": err_type, "error": err_msg})
                prompt, prev_norm = _build_repair_prompt(
                    base=base,
                    attempt_idx=attempt_idx,
                    stage="json_parse",
                    category="malformed",
                    error=err_msg,
                    prev_obj=None,
                    raw_text=resp.text,
                    prev_norm=prev_norm,
                    prev_category=prev_category,
                )
                prev_category = "malformed"
                continue

            try:
                c22_resp: C22Response = parse_c22_response(raw, as_of=question_date)
            except CLanguageError as exc:
                err_type = "c_language_error"
                err_msg = f"[{exc.category}] {exc}"
                attempts.append(
                    {
                        "attempt": attempt_idx + 1,
                        "stage": "plan_parse",
                        "error_type": err_type,
                        "category": exc.category,
                        "error": str(exc),
                        "json": raw,
                    }
                )
                prompt, prev_norm = _build_repair_prompt(
                    base=base,
                    attempt_idx=attempt_idx,
                    stage="plan_parse",
                    category=exc.category,
                    error=exc,
                    prev_obj=raw,
                    raw_text=resp.text,
                    prev_norm=prev_norm,
                    prev_category=prev_category,
                )
                prev_category = exc.category
                continue

            issues = verify_c22_response(question_text, c22_resp, known_tickers=known_set)
            if issues:
                hard_issues = [i for i in issues if i.code not in SOFT_VERIFIER_CODES]
                soft_issues = [i for i in issues if i.code in SOFT_VERIFIER_CODES]
                unreminded_soft = [i for i in soft_issues if i.code not in reminded_soft_codes]
                blocking_issues = hard_issues + (
                    unreminded_soft if (attempt_idx < max_attempts - 1 or not soft_issues) else []
                )
                # Nếu chỉ còn lỗi mềm và đã nhắc một lần trước đó (hoặc hết lượt sửa sau khi đã nhắc),
                # chấp nhận kế hoạch để tránh chặn nhầm các cách diễn đạt mới và ghi cờ vào log.
                if not blocking_issues and soft_issues and all(i.code in reminded_soft_codes for i in soft_issues):
                    soft_warnings_accepted = [i.to_dict() for i in soft_issues]
                    attempts.append(
                        {
                            "attempt": attempt_idx + 1,
                            "stage": "verifier_soft_accepted",
                            "error_type": None,
                            "issues": soft_warnings_accepted,
                            "error": "; ".join(f"[{i.code}@{i.step_id or 'plan'}] {i.message}" for i in soft_issues),
                            "json": raw,
                        }
                    )
                else:
                    report_issues = hard_issues + (unreminded_soft or soft_issues)
                    err_type = "c22_verification_error"
                    issue_msgs = "; ".join(
                        f"[{i.code}@{i.step_id or 'plan'}] {i.message}" for i in report_issues
                    )
                    err_msg = issue_msgs
                    reminded_soft_codes.update(i.code for i in soft_issues)
                    attempts.append(
                        {
                            "attempt": attempt_idx + 1,
                            "stage": "verifier",
                            "error_type": err_type,
                            "issues": [i.to_dict() for i in report_issues],
                            "error": issue_msgs,
                            "json": raw,
                        }
                    )
                    prompt, prev_norm = _build_repair_prompt(
                        base=base,
                        attempt_idx=attempt_idx,
                        stage="verifier",
                        category=report_issues[0].code,
                        error=issue_msgs,
                        prev_obj=raw,
                        raw_text=resp.text,
                        prev_norm=prev_norm,
                        prev_category=prev_category,
                    )
                    prev_category = report_issues[0].code
                    continue

            meta = ExecutionMeta(
                model=cfg.model,
                model_version=usage.model_version,
                seed=cfg.seed,
                temperature=cfg.temperature,
                num_llm_calls=usage.calls,
                latency_ms=usage.latency_ms,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
            )
            out = execute_plan(
                active_store,
                c22_resp.plan,
                question=question_text,
                question_id=question_id,
                question_date=question_date,
                config=self.rules,
                execution_meta=meta,
                decomposition=c22_resp.decomposition,
                extra_details={
                    "c_attempts": attempts,
                    "soft_warnings_accepted": soft_warnings_accepted,
                    "c_prompt": {"version": C22_PROMPT_VERSION, "sha256": C22_PROMPT_SHA256},
                },
            )
            errs = validate_output_contract(out)
            if errs:  # pragma: no cover
                err_type, err_msg = "contract_validation_error", "; ".join(errs)
                break
            rec = self._log(rid, question_id, question_date, cfg, usage, "ok", True, out.status.value, None, "", transcript)
            return PilotRunResult(output=out, validation_errors=(), log_record=rec)

        rec = self._log(rid, question_id, question_date, cfg, usage, parse_status, False, None, err_type, err_msg, transcript)
        return PilotRunResult(output=None, validation_errors=(err_msg,), log_record=rec, attempts=tuple(attempts))

    def _log(
        self,
        rid: str,
        qid: str,
        qdate: str | None,
        cfg: LLMConfig,
        usage: _Usage,
        parse_status: str,
        valid: bool,
        out_status: str | None,
        err_type: str | None,
        err_msg: str,
        transcript: list[str],
    ) -> RunLogRecord:
        raw = transcript[0] if len(transcript) == 1 else json.dumps(transcript, ensure_ascii=False)
        rec = RunLogRecord(
            run_id=rid,
            question_id=qid,
            question_date=qdate,
            pipeline_name=self.pipeline_name,
            model=cfg.model,
            model_version=usage.model_version,
            temperature=cfg.temperature,
            seed=cfg.seed,
            prompt_version=f"{cfg.prompt_version}|{C22_PROMPT_VERSION}",
            num_llm_calls=usage.calls,
            latency_ms=usage.latency_ms,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            parse_status=parse_status,
            contract_valid=valid,
            sandbox_status="not_used",
            output_status=out_status,
            error_type=err_type,
            error_message=err_msg,
            raw_response=raw,
        )
        if self.logger is not None:
            self.logger.write(rec)
        return rec


class MethodC22Pipeline(MethodC22):
    """Giao diện khởi tạo ``MethodC22`` từ bảng ``facts_df`` (TV1) + danh mục VN30."""

    def __init__(
        self,
        config: LLMConfig,
        client: LLMClient,
        *,
        facts_df: Any,
        companies_df: Any,
        system_prompt: str | None = None,
        logger: RunLogger | None = None,
        rules: RuleConfig | None = None,
        use_json_schema: bool = True,
    ) -> None:
        from ..etl.semantic_adapter import build_fact_store

        super().__init__(
            config,
            client,
            build_fact_store(facts_df, companies_df),
            rules=rules,
            logger=logger,
            system_prompt=system_prompt,
            use_json_schema=use_json_schema,
        )


def run_c22_offline(
    store: FactStore,
    plan_obj: dict[str, Any],
    *,
    question: str,
    question_id: str,
    question_date: str | None,
    config: RuleConfig | None = None,
    verify: bool = False,
) -> PipelineOutput:
    """Chạy offline một JSON ``c-query-2.2`` đã có sẵn (không gọi LLM) cho kiểm thử & Demo M5."""
    c22_resp = parse_c22_response(plan_obj, as_of=question_date)
    if verify:
        issues = verify_c22_response(question, c22_resp, known_tickers=set(store.tickers()))
        if issues:
            raise CLanguageError("; ".join(f"[{i.code}] {i.message}" for i in issues))
    return execute_plan(
        store,
        c22_resp.plan,
        question=question,
        question_id=question_id,
        question_date=question_date,
        config=config,
        decomposition=c22_resp.decomposition,
    )
