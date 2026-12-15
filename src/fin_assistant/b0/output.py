"""Chuẩn hóa đầu ra B0 → ``PipelineOutput`` (Output Contract v0.1 của TV3) để TV5 chấm chung.

``B0Answer.to_dict()`` giữ nguyên cho demo/truy vết nội bộ. Hàm ở đây chỉ **đổi hình thức**,
không tính lại hay sửa số:

- ``metric`` = chỉ số gốc + phép so sánh (``net_revenue_yoy``); cửa sổ chuyển sang nhãn kỳ
  (``2024Q4`` / ``FY2024`` / ``9M2024`` / ``TTM@2024-12-31`` / ngày cho số dư) — xem
  :mod:`fin_assistant.semantic.labels`.
- ``answer_type``: ``single`` (một mã, hoặc xếp hạng top-1), ``table`` (nhiều mã, lọc, kể cả 0 dòng),
  ``action`` (không trả số).
- Cảnh báo/đầu vào đổi nhãn kỳ cùng quy ước; mã cảnh báo riêng của lớp hiểu câu B0
  (``assumption``…) không thuộc 16 mã contract nên chuyển vào ``details``.
- Ứng viên làm rõ đổi sang từ vựng chung (``bank_nii`` → ``net_interest_income``…).
"""

from __future__ import annotations

import time
from datetime import date
from typing import Any

from ..pipelines.contract import (
    AnswerType,
    ExecutionMeta,
    InputRef,
    InterpretedQuery,
    MetricRow,
    PipelineOutput,
    Status,
    WarnCode,
    WarningItem,
)
from ..semantic.catalog import WINDOW_Q, parse_transform
from ..semantic.labels import (
    answer_period_label,
    candidate_token,
    contract_metric,
    input_period_label,
    warning_period_label,
)
from ..semantic.periods import Period
from ..semantic.result import MetricResult, MultiResult
from .system import B0Answer, B0System

PIPELINE_NAME = "B0"
B0_VERSION = "b0-1.2"
UNRESOLVED_METRIC = "unresolved"
_CONTRACT_CODES = frozenset(code.value for code in WarnCode)


class _Ctx:
    """Thông tin cần để đổi nhãn: chỉ số gốc, cửa sổ, nơi gom cảnh báo nội bộ của B0."""

    def __init__(self, metric: str | None, transform: str | None) -> None:
        self.metric = metric
        self.window = parse_transform(transform).window if metric else WINDOW_Q
        self.contract_metric = contract_metric(metric, transform) if metric else UNRESOLVED_METRIC
        self.internal_notes: list[dict[str, Any]] = []

    def period(self, label: str | None) -> str | None:
        if not label or self.metric is None:
            return label
        return answer_period_label(self.metric, Period.parse(label), self.window)

    def inputs(self, raw: list[dict[str, Any]]) -> tuple[InputRef, ...]:
        out = []
        for item in raw:
            item = dict(item, period=input_period_label(item["item_code"], item["period"]))
            out.append(InputRef.from_dict(item))
        return tuple(out)

    def warnings(self, raw: list[dict[str, Any]]) -> tuple[WarningItem, ...]:
        out = []
        for w in raw:
            if w["code"] not in _CONTRACT_CODES:
                self.internal_notes.append(w)
                continue
            period = warning_period_label(w.get("period"), code=w["code"], item_code=w.get("item_code"),
                                          metric=self.metric, window=self.window)
            out.append(WarningItem.from_dict(dict(w, period=period)))
        return tuple(out)

    def row(self, r: MetricResult) -> MetricRow:
        d = r.to_dict()
        return MetricRow(
            metric=self.contract_metric,
            ticker=r.ticker,
            period=self.period(r.period),
            status=Status(r.status.value),
            value=r.value,
            unit=r.unit,
            formula=r.formula,
            inputs=self.inputs(d["inputs"]),
            warnings=self.warnings(d["warnings"]),
            candidates=tuple(candidate_token(c) for c in r.candidates),
            details=dict(d["details"], internal_metric=r.metric, internal_period=r.period),
        )


def _uniform(values: list[Any]) -> Any:
    distinct = {v for v in values if v is not None}
    return distinct.pop() if len(distinct) == 1 else None


def to_pipeline_output(
    answer: B0Answer,
    *,
    question_id: str,
    scope: str = "consolidated",
    latency_ms: float = 0.0,
    pipeline: str = PIPELINE_NAME,
    execution_meta: ExecutionMeta | None = None,
) -> PipelineOutput:
    """Đổi một :class:`B0Answer` sang ``PipelineOutput`` hợp lệ theo Output Contract v0.1."""
    query = answer.query
    ctx = _Ctx(query.metric if query else answer.clarification_metric, query.transform if query else None)
    result = answer.result
    status = Status(answer.status.value)
    details: dict[str, Any] = {
        "question": answer.question,
        "interpretation": answer.interpretation,
        "query": query.to_dict() if query else None,
        "reason": answer.reason,
    }

    answer_type = AnswerType.ACTION
    ticker = period = None
    value: float | None = None
    unit = formula = None
    period_policy = None
    rows: tuple[MetricRow, ...] = ()
    excluded: tuple[MetricRow, ...] = ()
    inputs: tuple[InputRef, ...] = ()
    warnings: tuple[WarningItem, ...] = ()

    if isinstance(result, MetricResult):
        single = ctx.row(result)
        answer_type = AnswerType.SINGLE if status is Status.OK else AnswerType.ACTION
        ticker, period, value, unit, formula = single.ticker, single.period, single.value, single.unit, single.formula
        inputs, warnings = single.inputs, single.warnings
        details.update(single.details)
    elif isinstance(result, MultiResult):
        all_rows = tuple(ctx.row(r) for r in result.rows)
        excluded = tuple(ctx.row(r) for r in result.excluded)
        warnings = ctx.warnings([w.to_dict() for w in result.warnings])
        ok_rows = [r for r in all_rows if r.status is Status.OK]
        is_top1 = query is not None and query.op == "rank" and query.top_n == 1
        if status is Status.OK and is_top1 and len(ok_rows) == 1:
            # "Mã nào … lớn nhất?" → câu trả lời là một mã (đáp án Gold dạng single).
            top = ok_rows[0]
            answer_type = AnswerType.SINGLE
            ticker, period, value, unit, formula = top.ticker, top.period, top.value, top.unit, top.formula
            inputs, warnings = top.inputs, warnings + top.warnings
            details["rank"] = {"order": query.order, "top_n": 1,
                               "ranked": [r.to_dict() for r in all_rows], "excluded": [r.to_dict() for r in excluded]}
            excluded = ()
        else:
            answer_type = AnswerType.TABLE if status in (Status.OK, Status.EMPTY_VALID) else AnswerType.ACTION
            rows = all_rows
            period = _uniform([r.period for r in all_rows]) or ctx.period(_query_period(query))
            unit = _uniform([r.unit for r in all_rows])
            period_policy = result.period_policy
    elif query is not None:
        period = ctx.period(_query_period(query))
    else:
        if len(answer.clarification_tickers) == 1:
            ticker = answer.clarification_tickers[0]
        if answer.clarification_period is not None:
            period = answer.clarification_period

    if ctx.internal_notes:
        details["b0_internal_warnings"] = ctx.internal_notes

    tickers = tuple(query.tickers) if query else tuple(answer.clarification_tickers)
    if query:
        interpreted = InterpretedQuery(
            ticker=tickers[0] if len(tickers) == 1 else None,
            tickers=tickers,
            metric=ctx.contract_metric,
            period=period or query.period,
            transform=query.transform,
            scope=scope,
            assumptions=tuple(answer.assumptions),
        )
    elif tickers or period or answer.clarification_metric:
        interpreted = InterpretedQuery(
            ticker=tickers[0] if len(tickers) == 1 else None,
            tickers=tickers,
            metric=ctx.contract_metric if answer.clarification_metric else None,
            period=period,
            scope=scope,
            assumptions=tuple(answer.assumptions),
        )
    else:
        interpreted = InterpretedQuery(scope=scope, assumptions=tuple(answer.assumptions))

    return PipelineOutput(
        question_id=question_id,
        question_date=answer.question_date,
        pipeline=pipeline,
        status=status,
        answer_type=answer_type,
        metric=ctx.contract_metric,
        ticker=ticker,
        period=period,
        value=value if status is Status.OK else None,
        unit=unit,
        period_policy=period_policy,
        rows=rows,
        excluded=excluded,
        formula=formula or "",
        interpreted_query=interpreted,
        inputs=inputs,
        warnings=warnings,
        candidates=tuple(candidate_token(c) for c in answer.candidates),
        message=answer.text,
        execution_meta=execution_meta or ExecutionMeta(
            model="rule-based", model_version=B0_VERSION, seed=None, temperature=0.0,
            num_llm_calls=0, latency_ms=round(latency_ms, 3),
        ),
        details=details,
    )


def _query_period(query: Any) -> str | None:
    if query is None or query.period == "latest":
        return None
    return query.period


def answer_contract(
    system: B0System,
    question: str,
    *,
    question_id: str,
    question_date: date | str | None = None,
) -> PipelineOutput:
    """Chạy B0 trên một câu và trả thẳng ``PipelineOutput`` (đo thời gian chạy)."""
    start = time.perf_counter()
    answer = system.answer(question, question_date)
    latency_ms = (time.perf_counter() - start) * 1000
    tickers = answer.query.tickers if answer.query else answer.clarification_tickers
    scope = system.store.scope_of(tickers[0]) if len(tickers) == 1 else "consolidated"
    return to_pipeline_output(answer, question_id=question_id, scope=scope, latency_ms=latency_ms)
