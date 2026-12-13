"""Ví dụ giả (SYN_*) kiểm chứng chéo Output Contract v0.1 với bộ chuyển Gold và bộ chấm GĐ3.

Phục vụ rà soát chính sách chấm GĐ3 (TV3 - Lanh) trên dữ liệu tổng hợp, tuyệt đối không
chứa câu hỏi hay Gold thật và không sửa mã đóng băng GĐ3.
"""

from __future__ import annotations

from typing import Any

from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase3_gold import convert_keeper_gold
from fin_assistant.evaluation.scorer import score_case
from fin_assistant.pipelines.contract import (
    CONTRACT_VERSION,
    PipelineOutput,
    validate_output_contract,
)


def _valid_single_ok(
    *,
    question_id: str,
    pipeline: str,
    metric: str,
    ticker: str,
    period: str,
    value: float,
    unit: str,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "question_id": question_id,
        "question_date": "2026-11-29",
        "pipeline": pipeline,
        "status": "ok",
        "answer_type": "single",
        "metric": metric,
        "ticker": ticker,
        "period": period,
        "value": value,
        "unit": unit,
    }
    assert validate_output_contract(payload) == []
    return payload


def test_syn_c01_composite_metric_name_not_in_contract_or_prompts() -> None:
    pred = _valid_single_ok(
        question_id="SYN_C01",
        pipeline="A",
        metric="roe_minus_roa",
        ticker="SYN_A",
        period="TTM@2024-12-31",
        value=0.12,
        unit="pp",
    )
    questions = [
        {"id": "SYN_C01", "family_id": "roe_roa_spread", "tickers": ["SYN_A"], "period": "TTM@2024-12-31"}
    ]
    sealed = [{"question_id": "SYN_C01", "status": "ok", "value": 0.12, "unit": "pp"}]
    gold = GoldCase.from_dict(convert_keeper_gold(questions, sealed, {"roe_roa_spread": "roe_roa_spread"})[0])

    res = score_case(gold, pred)
    assert res.answered is True
    assert res.behavior_correct is False
    assert res.silent_wrong is True
    assert res.errors == ("metric mismatch",)


def test_syn_c02_unsupported_action_unresolved_metric() -> None:
    pred = {
        "contract_version": CONTRACT_VERSION,
        "question_id": "SYN_C02",
        "question_date": "2026-11-29",
        "pipeline": "B0",
        "status": "not_applicable",
        "answer_type": "action",
        "metric": "unresolved",
        "message": "Ngoài ngôn ngữ truy vấn.",
    }
    assert validate_output_contract(pred) == []

    questions = [
        {
            "id": "SYN_C02",
            "family_id": "conflicting_ownership_scope",
            "tickers": ["SYN_A"],
            "period": "FY2024",
        }
    ]
    sealed = [{"question_id": "SYN_C02", "status": "not_applicable", "value": None, "unit": None}]
    gold = GoldCase.from_dict(
        convert_keeper_gold(questions, sealed, {"conflicting_ownership_scope": "conflicting_ownership_scope"})[0]
    )

    res = score_case(gold, pred)
    assert res.predicted_status == res.expected_status == "not_applicable"
    assert res.behavior_correct is False
    assert res.errors == ("metric mismatch",)


def test_syn_c03_ok_table_vs_converter_hardcoded_single() -> None:
    pred = {
        "contract_version": CONTRACT_VERSION,
        "question_id": "SYN_C03",
        "question_date": "2026-11-29",
        "pipeline": "B0",
        "status": "ok",
        "answer_type": "table",
        "metric": "syn_composite",
        "rows": [
            {
                "metric": "syn_composite",
                "ticker": "SYN_A",
                "period": "2024Q4",
                "status": "ok",
                "value": 100.0,
                "unit": "VND",
            }
        ],
    }
    assert validate_output_contract(pred) == []

    questions = [{"id": "SYN_C03", "family_id": "syn_table_family", "tickers": ["SYN_A"], "period": "2024Q4"}]
    sealed = [{"question_id": "SYN_C03", "status": "ok", "value": 100.0, "unit": "VND"}]
    gold = GoldCase.from_dict(convert_keeper_gold(questions, sealed, {"syn_table_family": "syn_composite"})[0])

    assert gold.answer_type == "single"
    res = score_case(gold, pred)
    assert res.behavior_correct is False
    assert "answer_type mismatch" in res.errors


def test_syn_c04_from_multi_dict_non_ok_answer_type_table_vs_action() -> None:
    out = PipelineOutput.from_multi_dict(
        {
            "status": "missing_data",
            "metric": "net_revenue",
            "rows": [],
            "warnings": [
                {
                    "code": "missing_input",
                    "message": "Thiếu dữ liệu đầu vào.",
                    "ticker": "SYN_A",
                    "period": "2024Q4",
                    "item_code": "IS.NET_REVENUE",
                }
            ],
        },
        question_id="SYN_C04",
        pipeline="B",
        message="Thiếu dữ liệu đầu vào.",
    )
    assert out.answer_type.value == "table"
    assert validate_output_contract(out) == []

    questions = [{"id": "SYN_C04", "family_id": "syn_missing_family", "tickers": ["SYN_A"], "period": "2024Q4"}]
    sealed = [{"question_id": "SYN_C04", "status": "missing_data", "value": None, "unit": None}]
    gold = GoldCase.from_dict(convert_keeper_gold(questions, sealed, {"syn_missing_family": "net_revenue"})[0])

    assert gold.answer_type == "action"
    res = score_case(gold, out.to_dict())
    assert res.predicted_status == res.expected_status == "missing_data"
    assert res.behavior_correct is False
    assert "answer_type mismatch" in res.errors


def test_syn_c05_keeper_period_not_normalized_like_export_dev() -> None:
    pred = _valid_single_ok(
        question_id="SYN_C05",
        pipeline="C",
        metric="syn_ttm",
        ticker="SYN_A",
        period="TTM@2024-12-31",
        value=0.15,
        unit="ratio",
    )
    questions = [{"id": "SYN_C05", "family_id": "syn_ttm_family", "tickers": ["SYN_A"], "period": "FY2024"}]
    sealed = [{"question_id": "SYN_C05", "status": "ok", "value": 0.15, "unit": "ratio"}]
    gold = GoldCase.from_dict(convert_keeper_gold(questions, sealed, {"syn_ttm_family": "syn_ttm"})[0])

    assert gold.period == "FY2024"
    res = score_case(gold, pred)
    assert res.behavior_correct is False
    assert res.errors == ("period mismatch",)


def test_syn_c06_keeper_unit_pct_and_percentage_point_not_canonicalized() -> None:
    pred = _valid_single_ok(
        question_id="SYN_C06",
        pipeline="A",
        metric="syn_pct",
        ticker="SYN_A",
        period="FY2024",
        value=0.15,
        unit="ratio",
    )
    questions = [{"id": "SYN_C06", "family_id": "syn_pct_family", "tickers": ["SYN_A"], "period": "FY2024"}]
    sealed = [{"question_id": "SYN_C06", "status": "ok", "value": 15.0, "unit": "pct", "abs_tol": 0.01, "rel_tol": 0.0}]
    gold = GoldCase.from_dict(convert_keeper_gold(questions, sealed, {"syn_pct_family": "syn_pct"})[0])

    assert gold.unit == "pct"
    assert gold.value == 15.0
    res = score_case(gold, pred)
    assert res.behavior_correct is False
    assert "unit mismatch" in res.errors
    assert "value outside tolerance" in res.errors
