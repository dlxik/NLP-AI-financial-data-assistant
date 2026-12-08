"""Phương pháp C hoàn chỉnh: LLM sinh JSON ``c-query-1.0`` → bộ chuyển → bộ thực thi giới hạn → Output Contract.

Hai chế độ của GĐ3 (``benchmark/phase3``): ``max_repair_calls=0`` = lượt đầu không tự sửa; ``>0`` = tự sửa
với ngân sách lượt gọi cố định. Lượt sửa chỉ được nhận **thông báo lỗi của bộ chuyển** (JSON hỏng, trường
sai, kỳ/phép ngoài ngôn ngữ), không bao giờ nhận số liệu hay đáp án.

Mỗi lượt chạy ghi ``details.c_outcome`` để thống kê khả năng biểu đạt:

- ``expressed``: truy vấn chạy qua bộ thực thi (kết quả có thể là ok / thiếu dữ liệu / không xác định…);
- ``clarify``: LLM hỏi lại;
- ``unsupported:<category>``: LLM ghi nhận câu nằm ngoài ngôn ngữ;
- lượt hỏng sau hết ngân sách → không có Output Contract, ``error_type`` = ``c_language_error`` /
  ``json_parse_error`` (bộ chấm tính vào N như câu không trả lời).
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, replace
from typing import Any

from ..pipelines.config import LLMConfig
from ..pipelines.contract import ExecutionMeta, PipelineOutput, validate_output_contract
from ..pipelines.llm_client import LLMClient
from ..pipelines.logging import RunLogger, RunLogRecord
from ..pipelines.runner import PilotRunResult, extract_json_object
from ..semantic.rules import RuleConfig
from ..semantic.store import FactStore
from .executor import run_request
from .language import (
    C_LANGUAGE_VERSION,
    CLanguageError,
    CRequest,
    json_schema as c_query_json_schema,
    parse_request,
)
from .prompt import PROMPT_SHA256, PROMPT_VERSION, REPAIR_TEMPLATE, SYSTEM_PROMPT, user_prompt


def outcome_of(request: CRequest) -> str:
    if request.kind == "query":
        return "expressed"
    if request.kind == "clarify":
        return "clarify"
    return f"unsupported:{request.category}"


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


class MethodC:
    """Phương pháp C trên một ``FactStore`` (Snapshot đã khóa, hoặc store của một câu Dev giả lập)."""

    pipeline_name = "C"

    def __init__(self, config: LLMConfig, client: LLMClient, store: FactStore, *,
                 rules: RuleConfig | None = None, logger: RunLogger | None = None,
                 system_prompt: str = SYSTEM_PROMPT) -> None:
        self.config = config
        self.client = client
        self.store = store
        self.rules = rules
        self.logger = logger
        self.system_prompt = system_prompt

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
        store = store or self.store
        default_rf = {
            "type": "json_schema",
            "json_schema": {"name": "c_query_1_0", "schema": c_query_json_schema()},
        }
        cfg = replace(
            self.config,
            seed=seed_override if seed_override is not None else self.config.seed,
            max_repair_calls=(max_repair_calls_override if max_repair_calls_override is not None
                              else self.config.max_repair_calls),
            response_format=(self.config.response_format if self.config.response_format is not None
                             else default_rf),
        )
        rid = run_id or uuid.uuid4().hex[:12]
        base = user_prompt(question_text, question_date, store.tickers())
        prompt = base
        usage = _Usage(model_version=cfg.api_version or cfg.model)
        transcript: list[str] = []
        attempts: list[dict[str, Any]] = []
        err_type, err_msg, parse_status = "unknown_error", "", "ok"

        for _ in range(1 + max(0, cfg.max_repair_calls)):
            resp = self.client.generate(self.system_prompt, prompt, cfg)
            usage.add(resp)
            transcript.append(resp.text)
            try:
                raw = extract_json_object(resp.text)
                parse_status = "ok"
            except Exception as exc:  # noqa: BLE001 - mọi lỗi đọc JSON đều là lỗi định dạng của LLM
                parse_status, err_type, err_msg = "parse_error", "json_parse_error", f"JSON không đọc được: {exc}"
                attempts.append({"error_type": err_type, "error": err_msg})
                prompt = REPAIR_TEMPLATE.format(base=base, category="malformed", error=err_msg,
                                                language=C_LANGUAGE_VERSION)
                continue
            try:
                request = parse_request(raw, as_of=question_date)
            except CLanguageError as exc:
                err_type, err_msg = "c_language_error", f"[{exc.category}] {exc}"
                attempts.append({"error_type": err_type, "category": exc.category, "error": str(exc), "json": raw})
                prompt = REPAIR_TEMPLATE.format(base=base, category=exc.category, error=exc,
                                                language=C_LANGUAGE_VERSION)
                continue

            meta = ExecutionMeta(
                model=cfg.model, model_version=usage.model_version, seed=cfg.seed, temperature=cfg.temperature,
                num_llm_calls=usage.calls, latency_ms=usage.latency_ms, prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens, total_tokens=usage.total_tokens,
            )
            out = run_request(store, request, question=question_text, question_id=question_id,
                              question_date=question_date, config=self.rules, pipeline=self.pipeline_name,
                              execution_meta=meta,
                              extra_details={"c_outcome": outcome_of(request), "c_attempts": attempts,
                                             "c_prompt": {"version": PROMPT_VERSION, "sha256": PROMPT_SHA256}})
            errs = validate_output_contract(out)
            if errs:  # pragma: no cover - bộ thực thi dùng chung với B0 luôn sinh contract hợp lệ
                err_type, err_msg = "contract_validation_error", "; ".join(errs)
                break
            rec = self._log(rid, question_id, question_date, cfg, usage, "ok", True, out.status.value,
                            None, "", transcript)
            return PilotRunResult(output=out, validation_errors=(), log_record=rec)

        rec = self._log(rid, question_id, question_date, cfg, usage, parse_status, False, None,
                        err_type, err_msg, transcript)
        return PilotRunResult(output=None, validation_errors=(err_msg,), log_record=rec)

    def _log(self, rid: str, qid: str, qdate: str | None, cfg: LLMConfig, usage: _Usage, parse_status: str,
             valid: bool, out_status: str | None, err_type: str | None, err_msg: str,
             transcript: list[str]) -> RunLogRecord:
        raw = transcript[0] if len(transcript) == 1 else json.dumps(transcript, ensure_ascii=False)
        rec = RunLogRecord(
            run_id=rid, question_id=qid, question_date=qdate, pipeline_name=self.pipeline_name,
            model=cfg.model, model_version=usage.model_version, temperature=cfg.temperature, seed=cfg.seed,
            prompt_version=f"{cfg.prompt_version}|{PROMPT_VERSION}", num_llm_calls=usage.calls,
            latency_ms=usage.latency_ms, prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens, total_tokens=usage.total_tokens,
            parse_status=parse_status, contract_valid=valid, sandbox_status="not_used",
            output_status=out_status, error_type=err_type, error_message=err_msg, raw_response=raw,
        )
        if self.logger is not None:
            self.logger.write(rec)
        return rec


def run_offline(store: FactStore, request_json: dict[str, Any], *, question: str, question_id: str,
                question_date: str | None, pipeline: str = "C") -> PipelineOutput:
    """Chạy một JSON C đã có sẵn (không gọi LLM) — dùng cho kiểm thử bộ thực thi và bộ chạy chẩn đoán."""
    request = parse_request(request_json, as_of=question_date)
    return run_request(store, request, question=question, question_id=question_id,
                       question_date=question_date, pipeline=pipeline,
                       extra_details={"c_outcome": outcome_of(request)})


class MethodCPipeline(MethodC):
    """Phương pháp C khởi tạo từ bảng ``fact_financials`` (TV1) + danh mục VN30, cùng giao diện với A/B
    (``fin_assistant.pipelines.MethodCPipeline`` trỏ tới lớp này)."""

    def __init__(self, config: LLMConfig, client: LLMClient, *, facts_df: Any, companies_df: Any,
                 system_prompt: str | None = None, logger: RunLogger | None = None,
                 rules: RuleConfig | None = None) -> None:
        from ..etl.semantic_adapter import build_fact_store

        super().__init__(config, client, build_fact_store(facts_df, companies_df), rules=rules, logger=logger,
                         system_prompt=system_prompt or SYSTEM_PROMPT)
