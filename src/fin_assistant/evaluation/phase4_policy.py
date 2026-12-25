"""Candidate Phase 4 scoring checks layered over the frozen Phase 3 scorer.

The historical Phase 3 scorer and its sealed reports must remain reproducible.
These additional checks apply symmetrically to every Phase 4 method and are
not enabled by :func:`score_case` itself.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from typing import Any, Mapping, Sequence

from .models import CaseScore, GoldCase, ScoreSummary
from .phase3 import evaluate_phase3
from .scorer import score_batch, score_case
from .warnings import has_required_warning


def phase4_gold_from_dict(data: Mapping[str, Any]) -> GoldCase:
    """Load Phase 4 Gold while preserving exact integer VND values.

    ``GoldCase.from_dict`` intentionally converts numbers to float for the
    historical scorer. That loses one-VND precision above 2**53, so a Phase 4
    monetary Gold must carry an integer JSON value or a separate exact rational
    string (for averages that produce fractional VND) through this loader.
    """

    case = GoldCase.from_dict(data)
    if case.status == "ok" and case.answer_type == "single" and case.unit == "VND":
        value = data.get("value")
        exact = data.get("value_exact")
        if exact is not None:
            if not isinstance(exact, str):
                raise ValueError(f"Phase 4 VND value_exact must be a string: {case.question_id}")
            try:
                rational = Fraction(exact)
            except (ValueError, ZeroDivisionError) as exc:
                raise ValueError(f"Invalid Phase 4 VND value_exact: {case.question_id}") from exc
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"Phase 4 VND display value must be numeric: {case.question_id}")
            try:
                display = Fraction(str(value))
            except ValueError as exc:
                raise ValueError(f"Invalid Phase 4 VND display value: {case.question_id}") from exc
            if abs(display - rational) > Fraction(str(case.abs_tol)):
                raise ValueError(f"Phase 4 VND display differs from value_exact: {case.question_id}")
            return replace(case, value=rational)
        if type(value) is not int:
            raise ValueError(f"Phase 4 VND Gold needs integer value or value_exact: {case.question_id}")
        return replace(case, value=value)
    return case


def _exact_vnd_equal(actual: Any, expected: int | Fraction, *, abs_tol: float, rel_tol: float) -> bool:
    if isinstance(actual, bool) or not isinstance(actual, (int, float, Decimal)):
        return False
    # A parsed float cannot certify one-dong accuracy at this magnitude: many
    # distinct JSON decimal literals collapse to the same IEEE-754 value.
    if isinstance(actual, float) and abs(expected) >= 2**53:
        return False
    try:
        observed = Fraction(str(actual))
        target = Fraction(expected)
        absolute = Fraction(str(abs_tol))
        relative = Fraction(str(rel_tol))
    except (ValueError, ZeroDivisionError, OverflowError):
        return False
    if isinstance(actual, Decimal) and not actual.is_finite():
        return False
    limit = max(absolute, relative * max(abs(observed), abs(target)))
    return abs(observed - target) <= limit


def score_phase4_case(gold: GoldCase, prediction: Mapping[str, Any] | None) -> CaseScore:
    """Score a Phase 4 case without accepting unreviewed period equivalences.

    A Gold ``FY2024`` period is *not* automatically equivalent to
    ``TTM@2024-12-31``: equal end dates do not prove equal input windows,
    source versions or ownership scope. Any exception requires a reviewed,
    case-specific Gold amendment before the blind run.
    """

    if prediction is not None and prediction.get("error_type"):
        return replace(score_case(gold, None), errors=("invalid prediction error_type",))
    if prediction is None:
        return score_case(gold, None)
    # Only a reviewed, case-specific Gold amendment may admit another label.
    # The historical scorer remains exact-match and is never changed here.
    period = prediction.get("period")
    period_allowed = (period == gold.period or
                      isinstance(period, str) and period in gold.accepted_periods)
    comparison_gold = replace(gold, period=period) if period_allowed and period != gold.period else gold
    base = score_case(comparison_gold, prediction)
    errors = list(base.errors)
    metric = prediction.get("metric")
    if (gold.metric is None and isinstance(metric, str)
            and metric.strip().casefold() == "unresolved"
            and "metric unresolved" not in errors):
        errors.append("metric unresolved")
    if gold.family == "conflicting_ownership_scope" and gold.status == "needs_clarification":
        candidates = prediction.get("candidates")
        if isinstance(candidates, list) and any(
            candidate not in {"roe_ttm", "roe_total", "roe_basis", "period"}
            for candidate in candidates
        ):
            errors.append("irrelevant clarification candidate")

    if (gold.status == "ok" and gold.answer_type == "single" and gold.unit == "VND"
            and prediction.get("status") == "ok"):
        if not isinstance(gold.value, (int, Fraction)) or isinstance(gold.value, bool):
            errors.append("VND Gold lost exact precision")
        elif _exact_vnd_equal(prediction.get("value"), gold.value,
                              abs_tol=gold.abs_tol, rel_tol=gold.rel_tol):
            errors = [error for error in errors if error != "value outside tolerance"]
        elif "value outside tolerance" not in errors:
            errors.append("value outside tolerance")

    # The Phase 3 scorer only checks top-level ticker/period for an ok/single
    # answer (and period for one ROE clarification family). Phase 4 questions
    # explicitly include this context even when the correct action is to ask,
    # refuse, or report missing data. Preserve both fields in every status.
    if gold.ticker is not None and prediction.get("ticker") != gold.ticker:
        if "ticker mismatch" not in errors:
            errors.append("ticker mismatch")
    if gold.period is not None and not period_allowed:
        if "period mismatch" not in errors:
            errors.append("period mismatch")

    if tuple(errors) == base.errors:
        return base

    wrong_answer = base.answered and bool(errors)
    required_warning_present = has_required_warning(
        prediction, gold.required_warning_codes,
        ticker=gold.ticker, period=gold.period,
    )
    return replace(
        base,
        behavior_correct=not errors,
        wrong_answer=wrong_answer,
        silent_wrong=wrong_answer and not required_warning_present,
        errors=tuple(errors),
    )


def score_phase4_batch(
    gold_cases: Sequence[GoldCase], predictions: Sequence[Mapping[str, Any]],
) -> ScoreSummary:
    """Keep missing/duplicate jobs in N while applying the Phase 4 checks."""

    if len({case.question_id for case in gold_cases}) != len(gold_cases):
        raise ValueError("duplicate Gold question_id")
    base = score_batch(gold_cases, predictions)
    by_id = {str(prediction.get("question_id", "")): prediction for prediction in predictions}
    cases = tuple(
        old if old.errors == ("duplicate prediction question_id",)
        else score_phase4_case(gold, by_id.get(gold.question_id))
        for gold, old in zip(gold_cases, base.cases)
    )
    return ScoreSummary(cases=cases, extra_prediction_ids=base.extra_prediction_ids)


def evaluate_phase4(
    gold_cases: Sequence[GoldCase],
    plan: Mapping[str, Any],
    collected: Sequence[Mapping[str, Any]],
    *,
    contrast_pairs: Mapping[str, Sequence[str]] | None = None,
    bootstrap_draws: int = 2000,
    bootstrap_seed: int = 20261220,
    decision_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Score a frozen Phase 4 session with shared family-cluster bootstrap draws.

    This reuses Phase 3's custody/job accounting but injects the Phase 4
    case policy. No Test/Gold is embedded here; the caller supplies the
    approved Gold and original collected log after independent adjudication.
    """

    return evaluate_phase3(
        gold_cases, plan, collected, contrast_pairs=contrast_pairs,
        bootstrap_draws=bootstrap_draws, bootstrap_seed=bootstrap_seed,
        case_scorer=score_phase4_case, report_version="phase4-tv5-v1",
        pipeline_by_method={"C1": "C"},
        decision_rows=decision_rows,
    )
