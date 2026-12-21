"""Synthetic Phase 4 adjudication fixtures; no private Test/Gold content."""

from __future__ import annotations

import pytest

from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase4_policy import (
    evaluate_phase4,
    phase4_gold_from_dict,
    score_phase4_batch,
    score_phase4_case,
)


def gold(**changes):
    case = {
        "question_id": "SYN_P4",
        "family": "roe_roa_spread",
        "status": "ok",
        "answer_type": "single",
        "metric": None,
        "ticker": "SYN",
        "period": "FY2024",
        "value": -0.02,
        "unit": "pp",
        "abs_tol": 1e-10,
        "rel_tol": 0,
    }
    case.update(changes)
    return GoldCase.from_dict(case)


def prediction(**changes):
    output = {
        "question_id": "SYN_P4",
        "status": "ok",
        "answer_type": "single",
        "metric": "synthetic_formula",
        "ticker": "SYN",
        "period": "FY2024",
        "value": -0.02,
        "unit": "pp",
        "warnings": [],
    }
    output.update(changes)
    return output


def test_exact_case_and_absolute_tolerance_boundary():
    # Stay just inside the boundary; decimal fractions are not exact binary floats.
    assert score_phase4_case(gold(), prediction(value=-0.02 + 0.9e-10)).behavior_correct
    outside = score_phase4_case(gold(), prediction(value=-0.02 + 1.1e-10))
    assert outside.answered and outside.wrong_answer and outside.silent_wrong
    assert "value outside tolerance" in outside.errors


@pytest.mark.parametrize(
    ("change", "expected_error"),
    [
        ({"value": -2.0}, "value outside tolerance"),
        ({"unit": "ratio"}, "unit mismatch"),
        ({"ticker": "OTHER"}, "ticker mismatch"),
        ({"period": "2024Q4"}, "period mismatch"),
        ({"period": "TTM@2024-12-31"}, "period mismatch"),
    ],
)
def test_wrong_scale_unit_ticker_or_period_is_not_silently_accepted(change, expected_error):
    result = score_phase4_case(gold(), prediction(**change))
    assert result.answered and result.wrong_answer and result.silent_wrong
    assert expected_error in result.errors


def test_unresolved_with_padding_is_not_valid_composite_metric():
    result = score_phase4_case(gold(), prediction(metric="  unresolved  "))
    assert result.wrong_answer and "metric unresolved" in result.errors


def test_missing_data_is_an_action_not_an_answer_and_keeps_context():
    expected = gold(status="missing_data", answer_type="action", value=None, unit=None)
    good = prediction(status="missing_data", answer_type="action", value=None, unit=None)
    result = score_phase4_case(expected, good)
    assert result.behavior_correct and not result.answered
    wrong_context = score_phase4_case(expected, {**good, "ticker": "OTHER"})
    assert not wrong_context.behavior_correct and not wrong_context.answered
    assert "ticker mismatch" in wrong_context.errors


def test_empty_valid_table_counts_as_answer_but_missing_data_does_not():
    expected = gold(status="empty_valid", answer_type="table", value=None, unit=None, ticker=None, period=None)
    good = prediction(status="empty_valid", answer_type="table", value=None, unit=None,
                      ticker=None, period=None, rows=[])
    assert score_phase4_case(expected, good).answered
    assert score_phase4_case(expected, good).behavior_correct
    bad = score_phase4_case(expected, {**good, "rows": [{"ticker": "SYN"}]})
    assert bad.answered and bad.silent_wrong


def test_correct_roe_clarification_needs_candidates_and_original_context():
    expected = gold(family="conflicting_ownership_scope", status="needs_clarification",
                    answer_type="action", value=None, unit=None,
                    required_candidates=["roe_ttm", "roe_total"])
    good = prediction(status="needs_clarification", answer_type="action", value=None,
                      unit=None, candidates=["period", "roe_basis"])
    result = score_phase4_case(expected, good)
    assert result.behavior_correct and not result.answered
    assert not score_phase4_case(expected, {**good, "period": None}).behavior_correct
    assert not score_phase4_case(expected, {**good, "ticker": None}).behavior_correct
    assert not score_phase4_case(expected, {**good, "candidates": ["period"]}).behavior_correct
    excessive = score_phase4_case(expected, {**good, "candidates": ["period", "roe_basis", "net_revenue"]})
    assert "irrelevant clarification candidate" in excessive.errors


def test_unnecessary_clarification_and_refusal_do_not_become_answers():
    clarify = score_phase4_case(gold(), prediction(status="needs_clarification",
                           answer_type="action", value=None, unit=None, candidates=["roe_basis"]))
    refusal = score_phase4_case(gold(), prediction(status="not_applicable",
                           answer_type="action", value=None, unit=None))
    assert clarify.unnecessary_clarification and not clarify.answered
    assert not refusal.behavior_correct and not refusal.answered


def test_record_with_error_type_is_kept_in_n_but_not_scored_as_answer():
    invalid = score_phase4_case(gold(), prediction(error_type="json_parse_error"))
    assert not invalid.answered and not invalid.behavior_correct
    assert invalid.errors == ("invalid prediction error_type",)


def test_vnd_tolerance_is_not_applied_to_ratio_or_pp():
    money = phase4_gold_from_dict({**gold(value=1000, unit="VND", abs_tol=1.0).__dict__,
                                   "value": 1000})
    assert score_phase4_case(money, prediction(value=1001, unit="VND")).behavior_correct
    assert not score_phase4_case(gold(), prediction(value=0.5)).behavior_correct


def test_multiplicative_how_many_times_uses_times_not_ratio():
    expected = gold(value=2.5, unit="times", abs_tol=1e-10)
    assert score_phase4_case(expected, prediction(value=2.5, unit="times")).behavior_correct
    assert "unit mismatch" in score_phase4_case(
        expected, prediction(value=2.5, unit="ratio")
    ).errors


def test_large_vnd_values_are_compared_as_integers_not_rounded_floats():
    raw = {
        "question_id": "SYN_P4", "family": "asset_funding_bridge", "status": "ok",
        "answer_type": "single", "metric": None, "ticker": "SYN",
        "period": "FY2024", "value": 10**17 + 1, "unit": "VND",
        "abs_tol": 1, "rel_tol": 0,
    }
    exact = phase4_gold_from_dict(raw)
    assert type(exact.value) is int
    assert score_phase4_case(exact, prediction(value=10**17 + 1, unit="VND")).behavior_correct
    assert score_phase4_case(exact, prediction(value=10**17 + 2, unit="VND")).behavior_correct
    wrong = score_phase4_case(exact, prediction(value=10**17 + 10, unit="VND"))
    assert wrong.silent_wrong and "value outside tolerance" in wrong.errors
    rounded_float = score_phase4_case(exact, prediction(value=float(10**17 + 1), unit="VND"))
    assert rounded_float.wrong_answer  # the JSON number no longer proves 1-VND accuracy
    with pytest.raises(ValueError, match="integer value or value_exact"):
        phase4_gold_from_dict({**raw, "value": float(raw["value"])})


def test_fractional_vnd_gold_keeps_exact_rational_separate_from_display_float():
    # Averaging three integer source cells can yield a third of one VND.
    raw = {
        "question_id": "SYN_P4", "family": "asset_funding_bridge", "status": "ok",
        "answer_type": "single", "metric": None, "ticker": "SYN",
        "period": "FY2024", "value": 1000.3333333333,
        "value_exact": "3001/3", "unit": "VND", "abs_tol": 1, "rel_tol": 0,
    }
    exact = phase4_gold_from_dict(raw)
    assert str(exact.value) == "3001/3"
    assert score_phase4_case(exact, prediction(value=1000, unit="VND")).behavior_correct
    assert "value outside tolerance" in score_phase4_case(
        exact, prediction(value=1002, unit="VND")
    ).errors
    with pytest.raises(ValueError, match="display differs"):
        phase4_gold_from_dict({**raw, "value": 1003.0})


def test_phase4_batch_preserves_missing_and_duplicate_jobs_in_denominator():
    cases = [gold(question_id="q1"), gold(question_id="q2"), gold(question_id="q3")]
    predictions = [prediction(question_id="q1"), prediction(question_id="q2"),
                   prediction(question_id="q2")]
    summary = score_phase4_batch(cases, predictions).to_dict()
    assert summary["N"] == 3
    assert summary["A"] == 1
    assert summary["W"] == 0
    assert summary["behavior_correct_count"] == 1
    assert summary["overall_correct_A_minus_W_over_N"] == pytest.approx(1 / 3)
    assert summary["cases"][1]["errors"] == ["duplicate prediction question_id"]
    assert summary["cases"][2]["errors"] == ["missing prediction"]


def test_phase4_bootstrap_and_contrast_reuse_frozen_job_accounting():
    cases = [gold(question_id="SYN_A", family="family_one", value=2.0, unit="times"),
             gold(question_id="SYN_B", family="family_one", value=3.0, unit="times")]
    jobs = [
        {"job_id": f"{method}.{qid}", "method": method, "mode": "repair",
         "run": 1, "seed": 11, "question_id": qid}
        for method in ("C2.1", "C2.2") for qid in ("SYN_A", "SYN_B")
    ]
    collected = [
        {**job, "collection_status": "collected", "output": {
            **prediction(question_id=job["question_id"], unit="times",
                         value=(2.0 if job["question_id"] == "SYN_A" else
                                3.0 if job["method"] == "C2.2" else 2.0)),
            "contract_version": "0.1", "pipeline": job["method"],
        }}
        for job in jobs
    ]
    report = evaluate_phase4(cases, {"jobs": jobs}, collected,
                             contrast_pairs={"synthetic_pair": ["SYN_A", "SYN_B"]},
                             bootstrap_draws=25, bootstrap_seed=11)
    assert report["report_version"] == "phase4-tv5-v1"
    assert report["bootstrap"]["unit"] == "family"
    assert report["bootstrap"]["shared_draws"] is True
    assert report["per_run"]["C2.1/repair/1"]["contrast_pair_accuracy"] == 0
    assert report["per_run"]["C2.2/repair/1"]["contrast_pair_accuracy"] == 1
    assert "cases" not in report["per_run"]["C2.2/repair/1"]["summary"]


def test_phase4_pipeline_label_must_match_planned_method():
    case = gold(question_id="SYN_A")
    job = {"job_id": "C2.1.repair.11.SYN_A", "method": "C2.1", "mode": "repair",
           "run": 1, "seed": 11, "question_id": "SYN_A"}
    row = {**job, "collection_status": "collected", "output": {
        **prediction(question_id="SYN_A"), "contract_version": "0.1", "pipeline": "C2.1"}}
    good = evaluate_phase4([case], {"jobs": [job]}, [row], bootstrap_draws=5)
    assert good["per_run"]["C2.1/repair/1"]["summary"]["behavior_correct_count"] == 1
    row["output"] = {**row["output"], "pipeline": "C"}
    bad = evaluate_phase4([case], {"jobs": [job]}, [row], bootstrap_draws=5)
    assert bad["per_run"]["C2.1/repair/1"]["contract_invalid_count"] == 1


def test_registered_period_equivalence_is_case_specific_and_year_specific():
    case = gold(accepted_periods=["FY2024", "TTM@2024-12-31"])
    assert score_phase4_case(case, prediction(period="TTM@2024-12-31")).behavior_correct
    assert "period mismatch" in score_phase4_case(
        case, prediction(period="TTM@2023-12-31")
    ).errors
    strict = gold()
    assert "period mismatch" in score_phase4_case(
        strict, prediction(period="TTM@2024-12-31")
    ).errors
    assert "period mismatch" in score_phase4_case(
        case, prediction(period="2024Q4")
    ).errors
