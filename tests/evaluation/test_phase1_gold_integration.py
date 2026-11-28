"""Contract checks against TV4's exported Gold, not model-accuracy results."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from fin_assistant.evaluation import score_batch, score_case
from fin_assistant.evaluation.io import load_gold


GOLD_PATH = Path(__file__).parents[2] / "benchmark/phase1/evaluation/gold.json"


@pytest.fixture(scope="module")
def pilot_gold():
    return load_gold(GOLD_PATH)


def _case(cases, question_id):
    return next(case for case in cases if case.question_id == question_id)


def _prediction(case, **changes):
    prediction = {
        "question_id": case.question_id,
        "status": case.status,
        "answer_type": case.answer_type,
        "metric": case.metric,
        "ticker": case.ticker,
        "period": case.period,
        "value": case.value,
        "unit": case.unit,
        "rows": [],
        "warnings": [],
        "candidates": sorted(case.required_candidates),
    }
    prediction.update(changes)
    return prediction


def test_export_loads_with_expected_coverage(pilot_gold):
    assert len(pilot_gold) == 30
    assert len({case.question_id for case in pilot_gold}) == 30
    assert Counter(case.status for case in pilot_gold) == {
        "ok": 23,
        "needs_clarification": 5,
        "empty_valid": 1,
        "missing_data": 1,
    }
    assert all(case.family for case in pilot_gold)


@pytest.mark.parametrize(
    ("question_id", "mutation", "expected_error"),
    [
        ("P01", {"value": 17607817805892}, "value outside tolerance"),
        ("P04", {"period": "2023Q4"}, "period mismatch"),
        ("P02", {"ticker": "HPG"}, "ticker mismatch"),
    ],
)
def test_real_pilot_gold_catches_answer_mutations(
    pilot_gold, question_id, mutation, expected_error
):
    case = _case(pilot_gold, question_id)
    result = score_case(case, _prediction(case, **mutation))
    assert result.wrong_answer
    assert result.silent_wrong
    assert expected_error in result.errors


@pytest.mark.parametrize("question_id", ["P18", "P19", "P28"])
@pytest.mark.parametrize("missing_field", ["ticker", "period"])
def test_required_warning_must_name_both_expected_ticker_and_period(
    pilot_gold, question_id, missing_field
):
    case = _case(pilot_gold, question_id)
    warning = {
        "code": next(iter(case.required_warning_codes)),
        "message": "Thiếu dữ liệu hoặc chỉ tiêu không áp dụng.",
        "severity": "warning",
        "ticker": case.ticker,
        "period": case.period,
    }
    assert score_case(case, _prediction(case, warnings=[warning])).behavior_correct
    warning[missing_field] = None
    result = score_case(case, _prediction(case, warnings=[warning]))
    assert not result.behavior_correct
    assert "missing specific required warning" in result.errors


def test_always_clarify_fails_on_real_pilot(pilot_gold):
    predictions = [
        _prediction(case, status="needs_clarification", answer_type="action")
        for case in pilot_gold
    ]
    report = score_batch(pilot_gold, predictions)
    assert report.n == 30
    assert report.a == 0
    assert report.unnecessary_clarification_count == 25
    assert report.behavior_correct_count < report.n
