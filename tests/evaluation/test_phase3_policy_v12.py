from __future__ import annotations

from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase3_gold import convert_keeper_gold
from fin_assistant.evaluation.scorer import score_case


def _clarify_gold() -> GoldCase:
    return GoldCase.from_dict({
        "question_id": "SYN_ROE", "status": "needs_clarification", "answer_type": "action",
        "metric": None, "period": "FY2024", "family": "conflicting_ownership_scope",
        "required_candidates": ["roe_ttm", "roe_total"],
    })


def test_roe_basis_expands_only_for_ownership_conflict():
    gold = _clarify_gold()
    base = {"status": "needs_clarification", "answer_type": "action",
            "metric": "roe_basis", "period": "FY2024"}
    assert score_case(gold, {**base, "candidates": ["period", "roe_basis"]}).behavior_correct
    assert not score_case(gold, {**base, "candidates": ["period"]}).behavior_correct
    unresolved = score_case(gold, {**base, "metric": "unresolved",
                                         "candidates": ["roe_basis"]})
    assert not unresolved.behavior_correct
    assert "metric unresolved" in unresolved.errors
    assert "period mismatch" in score_case(gold, {**base, "period": None,
                                                    "candidates": ["roe_basis"]}).errors
    other = GoldCase.from_dict({**gold.__dict__, "family": "other_family"})
    assert not score_case(other, {**base, "candidates": ["roe_basis"]}).behavior_correct


def test_null_metric_requires_nonempty_output_and_table_action_is_allowed():
    gold = GoldCase.from_dict({"question_id": "SYN", "status": "missing_data",
                               "answer_type": "action", "metric": None})
    base = {"status": "missing_data", "answer_type": "table", "value": None}
    assert score_case(gold, {**base, "metric": "synthetic_composite"}).behavior_correct
    assert not score_case(gold, {**base, "metric": "  "}).behavior_correct
    assert not score_case(gold, {**base, "metric": "unresolved"}).behavior_correct
    assert not score_case(gold, {**base, "metric": "synthetic_composite", "value": 1}).behavior_correct


def test_gold_conversion_scales_pp_and_maps_roe_candidates_without_touching_source():
    questions = [
        {"id": "SYN_PP", "family_id": "roe_roa_spread", "tickers": ["SYN"], "period": "FY2024"},
        {"id": "SYN_ROE", "family_id": "conflicting_ownership_scope", "tickers": ["SYN"],
         "period": "FY2024"},
    ]
    sealed = [
        {"question_id": "SYN_PP", "status": "ok", "value": 5.0, "unit": "pp",
         "abs_tol": 0.1, "rel_tol": 0.02},
        {"question_id": "SYN_ROE", "status": "needs_clarification", "value": None,
         "unit": None, "candidates": ["parent_profit_parent_equity", "total_profit_total_equity"]},
    ]
    rows = convert_keeper_gold(questions, sealed,
                               {"roe_roa_spread": None, "conflicting_ownership_scope": None},
                               pp_source_scale_100=True)
    assert rows[0]["metric"] is None
    assert rows[0]["value"] == 0.05
    assert rows[0]["abs_tol"] == 0.001
    assert rows[0]["rel_tol"] == 0.02
    assert rows[1]["required_candidates"] == ["roe_ttm", "roe_total"]
    assert sealed[0]["value"] == 5.0
