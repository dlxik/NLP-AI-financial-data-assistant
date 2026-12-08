from __future__ import annotations

import pytest

from fin_assistant.evaluation.phase3_gold import convert_keeper_gold


def fixture():
    questions = [
        {"id": "SYN_1", "family_id": "family", "tickers": ["SYN"], "period": "FY2024"},
        {"id": "SYN_2", "family_id": "clarify", "tickers": ["SYN"], "period": "FY2024"},
    ]
    sealed = [
        {"question_id": "SYN_1", "status": "ok", "value": 42, "unit": "VND", "abs_tol": 1, "rel_tol": 0},
        {"question_id": "SYN_2", "status": "needs_clarification", "value": None,
         "unit": None, "candidates": ["choice_a", "choice_b"]},
    ]
    return questions, sealed


def test_converter_joins_by_id_and_preserves_sealed_value():
    questions, sealed = fixture()
    rows = convert_keeper_gold(questions, list(reversed(sealed)),
                               {"family": "synthetic_metric", "clarify": "synthetic_choice"},
                               overrides={"SYN_2": {"required_warning_codes": ["synthetic_warning"]}})
    assert [r["question_id"] for r in rows] == ["SYN_1", "SYN_2"]
    assert rows[0]["value"] == 42
    assert rows[0]["abs_tol"] == 1
    assert rows[1]["answer_type"] == "action"
    assert rows[1]["required_candidates"] == ["choice_a", "choice_b"]
    assert rows[1]["required_warning_codes"] == ["synthetic_warning"]


def test_converter_refuses_missing_mapping_and_gold_mutation():
    questions, sealed = fixture()
    with pytest.raises(ValueError, match="missing reviewed metric"):
        convert_keeper_gold(questions, sealed, {"family": "metric"})
    with pytest.raises(ValueError, match="change sealed Gold"):
        convert_keeper_gold(questions, sealed, {"family": "metric", "clarify": "choice"},
                            overrides={"SYN_1": {"value": 7}})
    with pytest.raises(ValueError, match="identical unique IDs"):
        convert_keeper_gold(questions, sealed[:-1], {"family": "metric", "clarify": "choice"})
