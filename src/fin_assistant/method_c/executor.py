"""Bộ thực thi giới hạn phép toán của Phương pháp C.

Chỉ có ba phép (``lookup``, ``rank``, ``screen``) và chỉ gọi thư viện chỉ số của Semantic Layer —
**cùng các hàm** ``get_metric`` / ``get_metric_multi`` / ``rank`` / ``screen`` mà Phương pháp B gọi trong
sandbox — qua :func:`fin_assistant.semantic.query.execute`. Không có biểu thức, không có code.

Đường từ truy vấn tới Output Contract là :func:`fin_assistant.b0.system.answer_from_query` +
:func:`fin_assistant.b0.output.to_pipeline_output`, dùng chung với B0: cùng truy vấn → cùng đầu ra
(kể cả nhãn kỳ, cảnh báo, truy vết ``source_ref``). So sánh B0 vs C vì vậy chỉ đo lớp hiểu câu.
"""

from __future__ import annotations

from typing import Any

from ..b0.output import to_pipeline_output
from ..b0.system import B0Answer, DISCLAIMER, answer_from_query
from ..pipelines.contract import ExecutionMeta, PipelineOutput
from ..semantic.result import Status
from ..semantic.rules import RuleConfig
from ..semantic.store import FactStore
from .language import C_LANGUAGE_VERSION, UNSUPPORTED_CATEGORIES, CRequest

C_EXECUTOR_VERSION = "c-exec-1.0"


def answer_request(store: FactStore, request: CRequest, *, question: str, question_date: str | None,
                   config: RuleConfig | None = None, method: str = "C") -> B0Answer:
    """Thực thi một :class:`CRequest` → câu trả lời (cùng kiểu với B0)."""
    if request.kind == "query":
        assert request.query is not None
        return answer_from_query(store, question, question_date, request.query, config,
                                 assumptions=request.assumptions, method=method)
    if request.kind == "clarify":
        text = request.reason or "Câu hỏi chưa rõ, vui lòng làm rõ."
        return B0Answer(question, question_date, Status.NEEDS_CLARIFICATION, None, None,
                        interpretation="(hỏi lại trước khi dựng truy vấn)", candidates=request.candidates,
                        reason=request.reason, text=text, method=method,
                        clarification_metric=request.metric)
    label = UNSUPPORTED_CATEGORIES.get(request.category or "", request.category or "")
    reason = f"[{request.category}] {request.reason}"
    text = (f"Câu hỏi nằm ngoài ngôn ngữ truy vấn của hệ thống ({label}): {request.reason}\n{DISCLAIMER}")
    return B0Answer(question, question_date, Status.NOT_APPLICABLE, None, None,
                    interpretation="(ngoài ngôn ngữ truy vấn)", reason=reason, text=text, method=method,
                    clarification_metric=request.metric)


def run_request(
    store: FactStore,
    request: CRequest,
    *,
    question: str,
    question_id: str,
    question_date: str | None,
    config: RuleConfig | None = None,
    pipeline: str = "C",
    execution_meta: ExecutionMeta | None = None,
    extra_details: dict[str, Any] | None = None,
) -> PipelineOutput:
    """:class:`CRequest` → ``PipelineOutput`` (Output Contract v0.1), kèm yêu cầu gốc trong ``details``."""
    answer = answer_request(store, request, question=question, question_date=question_date,
                            config=config, method=pipeline)
    tickers = request.query.tickers if request.query else request.tickers
    scope = store.scope_of(tickers[0]) if len(tickers) == 1 else "consolidated"
    out = to_pipeline_output(answer, question_id=question_id, scope=scope, pipeline=pipeline,
                             execution_meta=execution_meta)
    out.details["c_request"] = request.to_dict()
    out.details["c_versions"] = {"language": C_LANGUAGE_VERSION, "executor": C_EXECUTOR_VERSION}
    if extra_details:
        out.details.update(extra_details)
    return out
