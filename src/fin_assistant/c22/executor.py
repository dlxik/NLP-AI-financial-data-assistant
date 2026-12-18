"""Bộ thực thi kế hoạch truy vấn con ``c-query-2.2`` dùng chung Semantic Layer & Output Contract."""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any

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
from ..semantic.rules import RuleConfig
from ..semantic.store import FactStore
from .schema import LOOKUP_OPS, C22_EXECUTOR_VERSION, C22_LANGUAGE_VERSION, DecompositionResult, PlanStep, SubQueryPlan, topological_order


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


def _eval_calc_op(
    step: PlanStep,
    left: PipelineOutput,
    right: PipelineOutput,
) -> tuple[float, str, str]:
    a, ua = left.value, left.unit
    b, ub = right.value, right.unit
    if a is None or b is None:
        raise _PlanArithmeticError(WarnCode.MISSING_INPUT, "Thiếu giá trị số ở bước phụ thuộc.")

    if step.op == "add":
        if ua != ub:
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể cộng {ua} với {ub}.")
        val, unit = a + b, ua or "VND"
        expr = f"({left.formula or left.metric} + {right.formula or right.metric})"
    elif step.op == "subtract":
        if ua != ub:
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể trừ {ua} cho {ub}.")
        val = a - b
        unit = "pp" if ua == "ratio" else (ua or "VND")
        expr = f"({left.formula or left.metric} - {right.formula or right.metric})"
    elif step.op == "diff_pp":
        if ua != "ratio" or ub != "ratio":
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, "diff_pp yêu cầu hai tỷ lệ 'ratio'.")
        val, unit = a - b, "pp"
        expr = f"({left.formula or left.metric} - {right.formula or right.metric}) [pp]"
    elif step.op == "avg":
        if ua != ub:
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể lấy trung bình {ua} và {ub}.")
        val, unit = (a + b) / 2.0, ua or "VND"
        expr = f"avg({left.formula or left.metric}, {right.formula or right.metric})"
    elif step.op == "multiply":
        if "ratio" not in (ua, ub):
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, "Phép nhân cần ít nhất một toán hạng 'ratio'.")
        val = a * b
        unit = (ub if ua == "ratio" else ua) or "VND"
        expr = f"({left.formula or left.metric} * {right.formula or right.metric})"
    elif step.op == "divide":
        if b == 0:
            raise _PlanArithmeticError(WarnCode.DENOMINATOR_NEAR_ZERO, "Mẫu số bằng 0.")
        if ua != ub and ub != "ratio":
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể chia {ua} cho {ub}.")
        val = a / b
        unit = "ratio" if ua == ub else (ua or "ratio")
        expr = f"({left.formula or left.metric}) / ({right.formula or right.metric})"
    elif step.op == "pct_change":
        if ua != ub:
            raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể tính % thay đổi giữa {ua} và {ub}.")
        if b <= 0:
            raise _PlanArithmeticError(WarnCode.NON_POSITIVE_BASE, f"Giá trị gốc <= 0 ({b}).")
        val, unit = (a - b) / b, "ratio"
        expr = f"(({left.formula or left.metric}) - ({right.formula or right.metric})) / ({right.formula or right.metric})"
    else:  # pragma: no cover
        raise _PlanArithmeticError(WarnCode.METRIC_NOT_APPLICABLE, f"Phép toán không hỗ trợ: {step.op}")

    if not math.isfinite(val):
        raise _PlanArithmeticError(WarnCode.EXTREME_VALUE, "Kết quả phép tính vượt phạm vi hữu hạn.")
    return val, unit, expr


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

    for step in ordered:
        if step.op in LOOKUP_OPS:
            assert step.request is not None
            step_out = run_request(
                store,
                step.request,
                question=question,
                question_id=question_id,
                question_date=question_date,
                config=config,
                pipeline="C2.2",
                execution_meta=execution_meta,
            )
            step_outputs[step.step_id] = step_out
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
                    "warnings": [w.code.value for w in step_out.warnings],
                }
            )
            continue

        left_out = step_outputs[step.operands[0]]
        right_out = step_outputs[step.operands[1]]
        all_inputs = _dedupe_inputs([*left_out.inputs, *right_out.inputs])
        all_warnings = _dedupe_warnings([*left_out.warnings, *right_out.warnings])

        failed = next(
            (src for src in (left_out, right_out) if src.status is not Status.OK),
            None,
        )
        if failed is not None:
            if first_error_step is None:
                first_error_step = step.step_id
            err_ticker = plan.output_ticker or failed.ticker or left_out.ticker or right_out.ticker
            err_period = plan.output_period or failed.period or left_out.period or right_out.period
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
            ticker = plan.output_ticker or left_out.ticker or right_out.ticker
            period = plan.output_period or left_out.period or right_out.period
            try:
                val, unit, expr = _eval_calc_op(step, left_out, right_out)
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
        trace_rows.append(
            {
                "step_id": step.step_id,
                "op": step.op,
                "operands": list(step.operands),
                "ticker": step_out.ticker,
                "period": step_out.period,
                "status": step_out.status.value,
                "value": step_out.value,
                "unit": step_out.unit,
                "inputs_count": len(step_out.inputs),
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
        scope = store.scope_of(ticker) if ticker else "consolidated"
        final_out = replace(
            final_out,
            metric=plan.output_metric or "formula",
            ticker=ticker,
            period=period,
            interpreted_query=InterpretedQuery(
                ticker=ticker,
                tickers=tickers,
                metric=plan.output_metric or "formula",
                period=period,
                scope=scope,
                assumptions=plan.assumptions,
            ),
        )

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
