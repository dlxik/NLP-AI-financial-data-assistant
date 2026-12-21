"""Bộ thực thi kế hoạch truy vấn con ``c-query-2.2`` dùng chung Semantic Layer & Output Contract."""

from __future__ import annotations

import math
import re
from dataclasses import replace
from datetime import date
from typing import Any, Iterable

from ..b0.output import UNRESOLVED_METRIC, to_pipeline_output
from ..b0.system import DISCLAIMER, B0Answer
from ..method_c.executor import run_request
from ..method_c.language import UNSUPPORTED_CATEGORIES
from ..pipelines.contract import (
    AnswerType,
    ExecutionMeta,
    InputRef,
    InterpretedQuery,
    PipelineOutput,
    Status,
    WarnCode,
    WarningItem,
)
from ..semantic.periods import Period
from ..semantic.rules import DEFAULT_RULES, RuleConfig
from ..semantic.store import FactStore
from .schema import (
    C22_EXECUTOR_VERSION,
    C22_EXTRA_METRICS,
    C22_LANGUAGE_VERSION,
    LOOKUP_OPS,
    DecompositionResult,
    PlanStep,
    SubQueryPlan,
    calc_unit,
    topological_order,
)

_FY_LABEL_RE = re.compile(r"^FY(\d{4})$", re.IGNORECASE)
_DATE_LABEL_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_YEAR_END_DATE_RE = re.compile(r"^(\d{4})-12-31$")
_QUARTER_OR_DATE_CUE_RE = re.compile(r"(?:\b(?:q|quý|quy)\s*[1-4]\b|31/12|31-12|-12-31)", re.IGNORECASE)


def _resolve_stock_period(
    store: FactStore,
    ticker: str,
    period_label: str | None,
    as_of: str | None,
) -> tuple[Period | None, str | None]:
    text = (period_label or "latest").strip()
    if text.lower() == "latest":
        p = store.latest_period(ticker, as_of)
        return (p, p.end_date().isoformat() if p else None)
    if m := _FY_LABEL_RE.match(text):
        p = Period(int(m.group(1)), 4)
        return p, p.end_date().isoformat()
    if _DATE_LABEL_RE.match(text):
        d = date.fromisoformat(text)
        p = Period(d.year, (d.month - 1) // 3 + 1)
        return p, p.end_date().isoformat()
    p = Period.parse(text)
    return p, p.end_date().isoformat()


def _execute_direct_stock_lookup(
    store: FactStore,
    step: PlanStep,
    *,
    item_code: str,
    question_id: str,
    question_date: str | None,
    execution_meta: ExecutionMeta | None,
    pipeline: str = "C2.2",
) -> PipelineOutput:
    ticker = step.tickers[0]
    metric = step.metric or item_code
    if not store.has_ticker(ticker):
        msg = f"Mã {ticker} không nằm trong danh mục dữ liệu."
        return PipelineOutput(
            question_id=question_id,
            question_date=question_date,
            pipeline=pipeline,
            status=Status.MISSING_DATA,
            answer_type=AnswerType.ACTION,
            metric=metric,
            ticker=ticker,
            period=step.period,
            value=None,
            unit=None,
            inputs=(),
            warnings=(WarningItem(WarnCode.OUT_OF_SCOPE_TICKER, msg, ticker, step.period, item_code),),
            message=msg,
            execution_meta=execution_meta,
        )

    period, period_str = _resolve_stock_period(store, ticker, step.period, question_date)
    if period is None:
        msg = f"Chưa có dữ liệu đã công bố cho {ticker} tới ngày {question_date}."
        return PipelineOutput(
            question_id=question_id,
            question_date=question_date,
            pipeline=pipeline,
            status=Status.MISSING_DATA,
            answer_type=AnswerType.ACTION,
            metric=metric,
            ticker=ticker,
            period=step.period,
            value=None,
            unit=None,
            inputs=(),
            warnings=(WarningItem(WarnCode.MISSING_INPUT, msg, ticker, step.period, item_code),),
            message=msg,
            execution_meta=execution_meta,
        )

    fact = store.lookup(ticker, item_code, period, as_of=question_date, period_type="Q")
    if fact is None:
        if store.is_published_later(ticker, period, question_date):
            code = WarnCode.NOT_YET_PUBLISHED
            msg = f"Số liệu {metric} ({item_code}) của {ticker} kỳ {period} công bố sau ngày hỏi {question_date}."
        else:
            code = WarnCode.MISSING_INPUT
            msg = f"Thiếu số liệu {metric} ({item_code}) của {ticker} kỳ {period}."
        return PipelineOutput(
            question_id=question_id,
            question_date=question_date,
            pipeline=pipeline,
            status=Status.MISSING_DATA,
            answer_type=AnswerType.ACTION,
            metric=metric,
            ticker=ticker,
            period=period_str,
            value=None,
            unit=None,
            inputs=(),
            warnings=(WarningItem(code, msg, ticker, str(period), item_code),),
            message=msg,
            execution_meta=execution_meta,
        )

    inp = InputRef(
        item_code=fact.item_code,
        ticker=fact.ticker,
        period=period_str,
        value=fact.value,
        unit=fact.unit,
        source_ref=fact.source_ref,
        source_report_id=fact.source_report_id,
        report_version=fact.report_version,
        as_of_date=fact.as_of_date.isoformat(),
        is_restated=fact.is_restated,
        derived_from=fact.derived_from,
    )
    warns: list[WarningItem] = []
    if fact.is_restated:
        warns.append(
            WarningItem(
                WarnCode.RESTATED_VALUE,
                f"{fact.item_code} {fact.ticker} {fact.period} đã điều chỉnh hồi tố (v{fact.report_version}).",
                fact.ticker,
                str(fact.period),
                fact.item_code,
                severity="info",
            )
        )
    if fact.derived_from:
        warns.append(
            WarningItem(
                WarnCode.DERIVED_VALUE,
                f"{fact.item_code} {fact.ticker} {fact.period} là chỉ tiêu suy xuất.",
                fact.ticker,
                str(fact.period),
                fact.item_code,
                severity="info",
            )
        )
    return PipelineOutput(
        question_id=question_id,
        question_date=question_date,
        pipeline=pipeline,
        status=Status.OK,
        answer_type=AnswerType.SINGLE,
        metric=metric,
        ticker=ticker,
        period=period_str,
        value=fact.value,
        unit=fact.unit,
        formula=item_code,
        inputs=(inp,),
        warnings=tuple(warns),
        interpreted_query=InterpretedQuery(
            ticker=ticker,
            tickers=(ticker,),
            metric=metric,
            period=period_str,
            scope=store.scope_of(ticker),
        ),
        message=f"{metric} ({ticker}, {period_str}) = {fact.value:g} {fact.unit}",
        execution_meta=execution_meta,
    )


def execute_lookup_step(
    store: FactStore,
    step: PlanStep,
    *,
    question: str,
    question_id: str,
    question_date: str | None,
    config: RuleConfig | None = None,
    execution_meta: ExecutionMeta | None = None,
    pipeline: str = "C2.2",
) -> PipelineOutput:
    """Chạy một bước tra cứu. C2.1 và C2.2 dùng chung để đọc cùng ô nguồn với cùng cảnh báo."""
    item_code: str | None = None
    if step.metric in C22_EXTRA_METRICS:
        item_code = C22_EXTRA_METRICS[step.metric]["item_code"]
    elif (
        step.op == "lookup"
        and step.metric == "total_liabilities"
        and step.change is None
        and len(step.tickers) == 1
        and store.group_of(step.tickers[0]) == "bank"
    ):
        item_code = "BS.TOTAL_LIABILITIES"
    if item_code is not None:
        return _execute_direct_stock_lookup(
            store,
            step,
            item_code=item_code,
            question_id=question_id,
            question_date=question_date,
            execution_meta=execution_meta,
            pipeline=pipeline,
        )
    assert step.request is not None
    return run_request(
        store,
        step.request,
        question=question,
        question_id=question_id,
        question_date=question_date,
        config=config,
        pipeline=pipeline,
        execution_meta=execution_meta,
    )


class _PlanArithmeticError(ValueError):
    def __init__(self, code: WarnCode, message: str) -> None:
        self.code = code
        super().__init__(message)


def _dedupe_inputs(items: list[InputRef]) -> tuple[InputRef, ...]:
    seen: dict[tuple[str, str, str, str, int], InputRef] = {}
    for ref in items:
        key = (ref.item_code, ref.ticker, ref.period, ref.source_ref, ref.report_version)
        seen.setdefault(key, ref)
    return tuple(seen.values())


def _dedupe_warnings(items: list[WarningItem]) -> tuple[WarningItem, ...]:
    seen: dict[tuple[str, str | None, str | None, str | None], WarningItem] = {}
    for warn in items:
        key = (warn.code.value, warn.ticker, warn.period, warn.item_code)
        seen.setdefault(key, warn)
    return tuple(seen.values())


def _build_action_output(
    *,
    store: FactStore,
    plan: SubQueryPlan,
    question: str,
    question_id: str,
    question_date: str | None,
    execution_meta: ExecutionMeta | None,
    decomposition: DecompositionResult | None,
    extra_details: dict[str, Any] | None,
) -> PipelineOutput:
    tickers = plan.tickers or (decomposition.tickers if decomposition else ())
    ticker = tickers[0] if len(tickers) == 1 else None
    scope = store.scope_of(ticker) if ticker else "consolidated"
    period = plan.period or (decomposition.periods[0] if decomposition and len(decomposition.periods) == 1 else None)

    if plan.kind == "clarify":
        reason = plan.reason or "Câu hỏi chưa rõ, vui lòng làm rõ."
        answer = B0Answer(
            question,
            question_date,
            Status.NEEDS_CLARIFICATION,
            None,
            None,
            interpretation="(c2.2 hỏi lại có bảo toàn ngữ cảnh)",
            candidates=plan.candidates,
            reason=reason,
            text=reason,
            method="C2.2",
            clarification_metric=plan.metric,
        )
        out = to_pipeline_output(
            answer, question_id=question_id, scope=scope, pipeline="C2.2", execution_meta=execution_meta
        )
        warn = WarningItem(WarnCode.AMBIGUOUS_QUESTION, reason, ticker, period, plan.metric or "ambiguity")
        out = replace(
            out,
            ticker=ticker,
            period=period,
            warnings=out.warnings + (warn,),
            interpreted_query=InterpretedQuery(
                ticker=ticker,
                tickers=tickers,
                metric=plan.metric,
                period=period,
                scope=scope,
            ),
        )
        c_outcome = "clarify"
    else:
        cat = plan.category or "operation_outside_language"
        label = UNSUPPORTED_CATEGORIES.get(cat, cat)
        reason = f"[{cat}] {plan.reason}"
        text = f"Câu hỏi nằm ngoài ngôn ngữ truy vấn c-query-2.2 ({label}): {plan.reason}\n{DISCLAIMER}"
        answer = B0Answer(
            question,
            question_date,
            Status.NOT_APPLICABLE,
            None,
            None,
            interpretation="(c2.2 ngoài ngôn ngữ truy vấn)",
            reason=reason,
            text=text,
            method="C2.2",
            clarification_metric=plan.metric,
        )
        out = to_pipeline_output(
            answer, question_id=question_id, scope=scope, pipeline="C2.2", execution_meta=execution_meta
        )
        warn = WarningItem(WarnCode.UNSUPPORTED_QUERY, reason, ticker, period, plan.metric or cat)
        out = replace(
            out,
            ticker=ticker,
            period=period,
            warnings=out.warnings + (warn,),
            interpreted_query=InterpretedQuery(
                ticker=ticker,
                tickers=tickers,
                metric=plan.metric or UNRESOLVED_METRIC,
                period=period,
                scope=scope,
            ),
        )
        c_outcome = f"unsupported:{cat}"

    out.details["c_outcome"] = c_outcome
    out.details["c_versions"] = {"language": C22_LANGUAGE_VERSION, "executor": C22_EXECUTOR_VERSION}
    out.details["c22_trace"] = {
        "decomposition": decomposition.to_dict() if decomposition else None,
        "plan": plan.to_dict(),
        "steps": [],
        "first_error_step": None,
    }
    if extra_details:
        out.details.update(extra_details)
    return out


def _equity_has_non_positive(
    step: PlanStep,
    out: PipelineOutput,
    by_id: dict[str, PlanStep],
    known: dict[str, bool],
) -> bool | None:
    """``None`` nếu bước không phải số dư vốn chủ; ngược lại cho biết có điểm vốn chủ nào ≤ 0 không.

    Nhận vốn chủ tra trực tiếp, ``vốn chủ − lợi ích không kiểm soát`` và tổng/bình quân các số đó.
    Biến động vốn chủ (cuối kỳ − đầu kỳ) không phải số dư nên không tính.
    """
    non_positive = out.value is not None and out.value <= 0
    if step.op == "lookup" and step.metric in ("equity_total", "equity_parent") and step.change is None:
        return non_positive
    if step.op == "subtract" and step.operands[0] in known and by_id[step.operands[1]].metric == "nci":
        return non_positive
    if step.op in ("add", "avg") and all(sid in known for sid in step.operands):
        return non_positive or any(known[sid] for sid in step.operands)
    return None


def _eval_calc_op(
    step: PlanStep,
    left: PipelineOutput,
    right: PipelineOutput,
    *,
    config: RuleConfig,
    negative_equity_base: bool = False,
) -> tuple[float, str, str]:
    a, ua = left.value, left.unit
    b, ub = right.value, right.unit
    if a is None or b is None:
        raise _PlanArithmeticError(WarnCode.MISSING_INPUT, "Thiếu giá trị số ở bước phụ thuộc.")

    unit = calc_unit(step.op, ua, ub, step.unit)
    if unit is None:
        raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể thực hiện '{step.op}' giữa {ua} và {ub}.")

    # R2 — ngưỡng "gần 0" là số tiền, chỉ áp cho mẫu số VND. Mẫu âm vẫn hợp lệ (vd mức tăng tài sản < 0).
    near_zero = ub == "VND" and abs(b) < config.near_zero_abs_vnd
    lf, rf = left.formula or left.metric, right.formula or right.metric
    if step.op == "add":
        val, expr = a + b, f"({lf} + {rf})"
    elif step.op == "subtract":
        val, expr = a - b, f"({lf} - {rf})"
    elif step.op == "diff_pp":
        val, expr = a - b, f"({lf} - {rf}) [pp]"
    elif step.op == "avg":
        val, expr = (a + b) / 2.0, f"avg({lf}, {rf})"
    elif step.op == "multiply":
        val, expr = a * b, f"({lf} * {rf})"
    elif step.op == "divide":
        if negative_equity_base:
            raise _PlanArithmeticError(WarnCode.NEGATIVE_EQUITY, "Vốn chủ sở hữu ở mẫu số <= 0, tỷ số không có ý nghĩa.")
        if b == 0:
            raise _PlanArithmeticError(WarnCode.DENOMINATOR_NEAR_ZERO, "Mẫu số bằng 0.")
        if near_zero:
            raise _PlanArithmeticError(WarnCode.DENOMINATOR_NEAR_ZERO, f"Mẫu số gần 0 ({b:g} VND).")
        val, expr = a / b, f"({lf}) / ({rf})"
    elif step.op == "pct_change":
        if b <= 0:
            raise _PlanArithmeticError(WarnCode.NON_POSITIVE_BASE, f"Giá trị gốc <= 0 ({b}).")
        if near_zero:
            raise _PlanArithmeticError(WarnCode.DENOMINATOR_NEAR_ZERO, f"Giá trị gốc gần 0 ({b:g} VND).")
        val, expr = (a - b) / b, f"(({lf}) - ({rf})) / ({rf})"
    else:  # pragma: no cover
        raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Phép toán không hỗ trợ: {step.op}")

    if not math.isfinite(val):
        raise _PlanArithmeticError(WarnCode.EXTREME_VALUE, "Kết quả phép tính vượt phạm vi hữu hạn.")
    return val, unit, expr


def _unique(items: Iterable[str | None]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(x for x in items if x))


def _end_quarter(label: str | None, *, flow: bool) -> int | None:
    """Chỉ số quý kết thúc của nhãn kỳ. Với ``flow`` chỉ nhận cửa sổ đủ 4 quý (FY, 12M, TTM)."""
    text = (label or "").strip().upper()
    if m := re.match(r"^(?:FY|12M)(\d{4})$", text):
        return Period(int(m.group(1)), 4).index
    if text.startswith("TTM@") if flow else _DATE_LABEL_RE.match(text):
        d = date.fromisoformat(text.removeprefix("TTM@"))
        return Period(d.year, (d.month - 1) // 3 + 1).index
    if not flow and (m := re.match(r"^(\d{4})Q([1-4])$", text)):
        return Period(int(m.group(1)), int(m.group(2))).index
    return None


_BALANCE_TERMS: dict[str, dict[str, float]] = {
    "total_assets": {"total_assets": 1.0},
    "total_liabilities": {"total_liabilities": 1.0},
    "equity_total": {"equity_total": 1.0},
    "nci": {"nci": 1.0},
    "equity_parent": {"equity_total": 1.0, "nci": -1.0},  # định nghĩa danh mục: mã 400 − mã 429
}
# Tử số (cả năm hoặc 4 quý) và số dư ở mẫu, lấy bình quân đầu kỳ và cuối kỳ.
_AVERAGE_RATIOS: dict[str, tuple[str, str]] = {
    "roe_ttm": ("npat_parent", "equity_parent"),
    "roe_total": ("npat", "equity_total"),
    "roa_ttm": ("npat", "total_assets"),
}
_SAME_PERIOD_RATIOS: dict[tuple[str | None, str | None, str], str] = {
    ("total_liabilities", "equity_total", "times"): "liabilities_to_equity",
    ("gross_profit", "net_revenue", "ratio"): "gross_margin",
    ("npat", "net_revenue", "ratio"): "net_margin",
}


def _balance_terms(step: PlanStep, by_id: dict[str, PlanStep]) -> dict[tuple[str, int], float] | None:
    """Viết bước số dư thành tổ hợp tuyến tính các ô gốc: ``{(khoản mục, quý): hệ số}``."""
    if step.op == "lookup":
        quarter = _end_quarter(step.period, flow=False)
        if step.metric not in _BALANCE_TERMS or step.change is not None or quarter is None:
            return None
        return {(item, quarter): coef for item, coef in _BALANCE_TERMS[step.metric].items()}
    weights = {"add": (1.0, 1.0), "subtract": (1.0, -1.0), "avg": (0.5, 0.5)}.get(step.op)
    if weights is None:
        return None
    total: dict[tuple[str, int], float] = {}
    for sid, weight in zip(step.operands, weights):
        terms = _balance_terms(by_id[sid], by_id)
        if terms is None:
            return None
        for key, coef in terms.items():
            total[key] = total.get(key, 0.0) + weight * coef
    return {key: coef for key, coef in total.items() if coef}


def _catalog_formula(plan: SubQueryPlan, by_id: dict[str, PlanStep], out_unit: str | None) -> str | None:
    """Mã chỉ số danh mục khi bước cuối đúng công thức của nó. Khác kỳ, khác mã hoặc khác phạm vi thì ``None``."""
    out_step = by_id.get(plan.output_step or "")
    if out_step is None or out_step.op != "divide":
        return None
    left, right = (by_id[sid] for sid in out_step.operands)
    if left.op != "lookup" or left.change is not None:
        return None
    if len({t for s in plan.steps for t in s.tickers}) != 1:
        return None

    if right.op == "lookup" and right.change is None:
        flow = left.metric != "total_liabilities"
        same_period = (
            (left.period or "").upper() == (right.period or "").upper()
            if flow
            else _end_quarter(left.period, flow=False) == _end_quarter(right.period, flow=False)
        )
        return _SAME_PERIOD_RATIOS.get((left.metric, right.metric, out_unit or "")) if same_period else None

    end = _end_quarter(left.period, flow=True)
    if end is None or out_unit != "ratio":
        return None
    actual = _balance_terms(right, by_id)
    for metric, (numerator, balance) in _AVERAGE_RATIOS.items():
        expected = {
            (item, quarter): 0.5 * coef for quarter in (end, end - 4) for item, coef in _BALANCE_TERMS[balance].items()
        }
        if left.metric == numerator and actual == expected:
            return metric
    return None


def _infer_canonical_metric(plan: SubQueryPlan, by_id: dict[str, PlanStep], out_unit: str | None) -> str:
    """Mã suy từ công thức đứng trước mã mô hình tự khai, vì công thức mới là thứ đã được tính."""
    declared = (plan.output_metric or "").strip()
    return _catalog_formula(plan, by_id, out_unit) or declared or "formula"


def _trace_inputs(out: PipelineOutput) -> list[dict[str, Any]]:
    """Các ô nguồn mà giá trị của bước này dựa vào (kể cả qua các bước trước)."""
    return [
        {
            "item_code": ref.item_code,
            "ticker": ref.ticker,
            "period": ref.period,
            "value": ref.value,
            "source_ref": ref.source_ref,
            "source_report_id": ref.source_report_id,
        }
        for ref in out.inputs
    ]


def execute_plan(
    store: FactStore,
    plan: SubQueryPlan,
    *,
    question: str,
    question_id: str,
    question_date: str | None,
    config: RuleConfig | None = None,
    execution_meta: ExecutionMeta | None = None,
    decomposition: DecompositionResult | None = None,
    extra_details: dict[str, Any] | None = None,
) -> PipelineOutput:
    """Thực thi kế hoạch ``SubQueryPlan`` thành ``PipelineOutput`` (Output Contract v0.1)."""
    if plan.kind != "plan":
        return _build_action_output(
            store=store,
            plan=plan,
            question=question,
            question_id=question_id,
            question_date=question_date,
            execution_meta=execution_meta,
            decomposition=decomposition,
            extra_details=extra_details,
        )

    ordered = topological_order(plan)
    step_outputs: dict[str, PipelineOutput] = {}
    trace_rows: list[dict[str, Any]] = []
    first_error_step: str | None = None
    by_id = plan.step_map()
    rules = config or DEFAULT_RULES
    # Mã và kỳ của các ô mà mỗi bước dựa vào, để bước trung gian không mang nhãn của đầu ra.
    step_tickers: dict[str, tuple[str, ...]] = {}
    step_periods: dict[str, tuple[str, ...]] = {}
    equity_steps: dict[str, bool] = {}

    def note_equity(step: PlanStep, out: PipelineOutput) -> None:
        flag = _equity_has_non_positive(step, out, by_id, equity_steps)
        if flag is not None:
            equity_steps[step.step_id] = flag

    for step in ordered:
        if step.op in LOOKUP_OPS:
            step_out = execute_lookup_step(
                store,
                step,
                question=question,
                question_id=question_id,
                question_date=question_date,
                config=config,
                execution_meta=execution_meta,
            )
            step_outputs[step.step_id] = step_out
            step_tickers[step.step_id] = _unique([step_out.ticker])
            step_periods[step.step_id] = _unique([step_out.period])
            note_equity(step, step_out)
            if step_out.status not in (Status.OK, Status.EMPTY_VALID) and first_error_step is None:
                first_error_step = step.step_id
            trace_rows.append(
                {
                    "step_id": step.step_id,
                    "op": step.op,
                    "metric": step_out.metric,
                    "ticker": step_out.ticker,
                    "period": step_out.period,
                    "status": step_out.status.value,
                    "value": step_out.value,
                    "unit": step_out.unit,
                    "inputs_count": len(step_out.inputs),
                    "inputs": _trace_inputs(step_out),
                    "warnings": [w.code.value for w in step_out.warnings],
                }
            )
            continue

        left_out = step_outputs[step.operands[0]]
        right_out = step_outputs[step.operands[1]]
        all_inputs = _dedupe_inputs([*left_out.inputs, *right_out.inputs])
        all_warnings = _dedupe_warnings([*left_out.warnings, *right_out.warnings])
        left_id, right_id = step.operands
        tickers = step_tickers[step.step_id] = _unique([*step_tickers[left_id], *step_tickers[right_id]])
        periods = step_periods[step.step_id] = _unique([*step_periods[left_id], *step_periods[right_id]])
        is_output = step.step_id == plan.output_step
        out_ticker = plan.output_ticker if is_output else None
        out_period = plan.output_period if is_output else None

        failed = next(
            (src for src in (left_out, right_out) if src.status is not Status.OK),
            None,
        )
        if failed is not None:
            if first_error_step is None:
                first_error_step = step.step_id
            err_ticker = out_ticker or failed.ticker or left_out.ticker or right_out.ticker
            err_period = out_period or failed.period or left_out.period or right_out.period
            step_out = replace(
                failed,
                answer_type=AnswerType.ACTION,
                metric=plan.output_metric or failed.metric or "formula",
                ticker=err_ticker,
                period=err_period,
                value=None,
                unit=None,
                inputs=all_inputs,
                warnings=all_warnings,
                formula=f"{left_out.metric} {step.op} {right_out.metric}",
            )
        else:
            ticker = out_ticker or left_out.ticker or right_out.ticker
            period = out_period or left_out.period or right_out.period
            try:
                val, unit, expr = _eval_calc_op(
                    step,
                    left_out,
                    right_out,
                    config=rules,
                    negative_equity_base=equity_steps.get(right_id, False),
                )
                step_out = PipelineOutput(
                    question_id=question_id,
                    question_date=question_date,
                    pipeline="C2.2",
                    status=Status.OK,
                    answer_type=AnswerType.SINGLE,
                    metric=plan.output_metric or f"{left_out.metric}_{step.op}_{right_out.metric}",
                    ticker=ticker,
                    period=period,
                    value=val,
                    unit=unit,
                    formula=expr,
                    inputs=all_inputs,
                    warnings=all_warnings,
                    message=f"{expr} = {val:g} {unit}",
                    execution_meta=execution_meta,
                )
            except _PlanArithmeticError as exc:
                if first_error_step is None:
                    first_error_step = step.step_id
                warn = WarningItem(exc.code, str(exc), ticker, period, step.op)
                step_out = PipelineOutput(
                    question_id=question_id,
                    question_date=question_date,
                    pipeline="C2.2",
                    status=Status.NOT_MEANINGFUL,
                    answer_type=AnswerType.ACTION,
                    metric=plan.output_metric or "formula",
                    ticker=ticker,
                    period=period,
                    value=None,
                    unit=None,
                    formula=f"{left_out.metric} {step.op} {right_out.metric}",
                    inputs=all_inputs,
                    warnings=_dedupe_warnings([*all_warnings, warn]),
                    message=str(exc),
                    execution_meta=execution_meta,
                )

        step_outputs[step.step_id] = step_out
        note_equity(step, step_out)
        trace_rows.append(
            {
                "step_id": step.step_id,
                "op": step.op,
                "operands": list(step.operands),
                "ticker": step_out.ticker if is_output else "; ".join(tickers) or None,
                "period": step_out.period if is_output else "; ".join(periods) or None,
                "status": step_out.status.value,
                "value": step_out.value,
                "unit": step_out.unit,
                "inputs_count": len(step_out.inputs),
                "inputs": _trace_inputs(step_out),
                "warnings": [w.code.value for w in step_out.warnings],
            }
        )

    assert plan.output_step is not None
    final_out = step_outputs[plan.output_step]
    is_single_lookup = len(plan.steps) == 1 and ordered[0].op in LOOKUP_OPS
    if not is_single_lookup:
        tickers = tuple(dict.fromkeys(t for s in plan.steps for t in s.tickers))
        ticker = plan.output_ticker or final_out.ticker or (tickers[0] if len(tickers) == 1 else None)
        period = plan.output_period or final_out.period
        if period and (m_ye := _YEAR_END_DATE_RE.match(period)) and not _QUARTER_OR_DATE_CUE_RE.search(question):
            period = f"FY{m_ye.group(1)}"
        scope = store.scope_of(ticker) if ticker else "consolidated"
        out_unit = final_out.unit
        if (
            final_out.status is Status.OK
            and plan.output_unit == "times"
            and final_out.unit == "ratio"
            and plan.step_map()[plan.output_step].op == "divide"
        ):
            out_unit = "times"
        out_metric = _infer_canonical_metric(plan, by_id, out_unit)
        final_out = replace(
            final_out,
            metric=out_metric,
            ticker=ticker,
            period=period,
            unit=out_unit,
            interpreted_query=InterpretedQuery(
                ticker=ticker,
                tickers=tickers,
                metric=out_metric,
                period=period,
                scope=scope,
                assumptions=plan.assumptions,
            ),
        )
    elif ordered[0].metric in C22_EXTRA_METRICS and plan.output_period:
        final_out = replace(final_out, period=plan.output_period)

    details = dict(final_out.details)
    details["c_outcome"] = "expressed"
    details["c_versions"] = {"language": C22_LANGUAGE_VERSION, "executor": C22_EXECUTOR_VERSION}
    details["c22_trace"] = {
        "decomposition": decomposition.to_dict() if decomposition else None,
        "plan": plan.to_dict(),
        "steps": trace_rows,
        "first_error_step": first_error_step,
    }
    if extra_details:
        details.update(extra_details)
    return replace(final_out, details=details)
