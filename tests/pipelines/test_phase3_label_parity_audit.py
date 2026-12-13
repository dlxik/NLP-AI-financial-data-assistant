"""Kiểm chứng giả lập 5 dạng lệch nhãn giữa adapter A/B và đường xuất B0/C trên bản khóa.

Chỉ dùng dữ liệu tổng hợp (SYN_A, SYN_B), không sửa mã đóng băng và không đụng dữ liệu Test.
"""

from __future__ import annotations

import pytest

from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.pipelines.methods import METHOD_A_SYSTEM_PROMPT, _normalize_semantic_payload
from fin_assistant.semantic.catalog import WINDOW_Q, WINDOW_TTM, WINDOW_YTD
from fin_assistant.semantic.labels import answer_period_label, candidate_token, contract_metric
from fin_assistant.semantic.periods import Period


@pytest.mark.parametrize(
    (
        "base_metric",
        "transform",
        "window",
        "semantic_metric_id",
        "unit",
        "value",
        "expected_b",
        "expected_b0c",
    ),
    [
        (
            "net_revenue",
            "yoy_delta",
            WINDOW_Q,
            "net_revenue_yoy_delta",
            "VND",
            100.0,
            ("net_revenue_yoy_delta", "2024Q4"),
            ("net_revenue_delta", "2024Q4"),
        ),
        (
            "net_revenue",
            "ttm",
            WINDOW_TTM,
            "net_revenue_ttm",
            "VND",
            400.0,
            ("net_revenue_ttm", "2024Q4"),
            ("net_revenue", "TTM@2024-12-31"),
        ),
        (
            "gross_margin",
            "ytd_yoy_pp",
            WINDOW_YTD,
            "gross_margin_ytd_yoy_pp",
            "pp",
            -0.00167,
            ("gross_margin_ytd_yoy_pp", "FY2024"),
            ("gross_margin_yoy_pp", "FY2024"),
        ),
        (
            "total_assets",
            None,
            WINDOW_Q,
            "total_assets",
            "VND",
            1000.0,
            ("total_assets", "2024Q4"),
            ("total_assets", "2024-12-31"),
        ),
        (
            "liabilities_to_equity",
            None,
            WINDOW_Q,
            "liabilities_to_equity",
            "times",
            1.5,
            ("liabilities_to_equity", "2024Q4"),
            ("liabilities_to_equity", "2024-12-31"),
        ),
    ],
)
def test_b_vs_b0c_five_label_divergences(
    base_metric: str,
    transform: str | None,
    window: str,
    semantic_metric_id: str,
    unit: str,
    value: float,
    expected_b: tuple[str, str],
    expected_b0c: tuple[str, str],
) -> None:
    raw_metric_result = {
        "metric": semantic_metric_id,
        "ticker": "SYN_A",
        "period": "Q4/2024",
        "status": "ok",
        "value": value,
        "unit": unit,
        "formula": "synthetic",
        "inputs": [],
        "warnings": [],
    }
    out = _normalize_semantic_payload(
        raw_metric_result,
        question_id="SYN_PAR",
        question_date="2026-11-29",
        pipeline_name="B",
    )
    assert validate_output_contract(out) == []
    assert (out["metric"], out["period"]) == expected_b

    b0c_label = (
        contract_metric(base_metric, transform),
        answer_period_label(base_metric, Period(2024, 4), window),
    )
    assert b0c_label == expected_b0c
    assert (out["metric"], out["period"]) != b0c_label


def test_method_a_passthrough_behavior_on_five_cases() -> None:
    # Ví dụ 4 trong METHOD_A_SYSTEM_PROMPT: biên cả năm điểm % đi thẳng không qua adapter đổi tên
    ex4 = {
        "status": "ok",
        "answer_type": "single",
        "metric": "net_margin_yoy_pp",
        "ticker": "SYN_B",
        "period": "FY2024",
        "value": 0.05,
        "unit": "pp",
    }
    out_ex4 = _normalize_semantic_payload(
        ex4,
        question_id="SYN_A_EX4",
        question_date="2026-11-29",
        pipeline_name="A",
    )
    assert validate_output_contract(out_ex4) == []
    assert (out_ex4["metric"], out_ex4["period"]) == ("net_margin_yoy_pp", "FY2024")
    assert "m24 - m23" in METHOD_A_SYSTEM_PROMPT
    assert "'unit': 'pp'" in METHOD_A_SYSTEM_PROMPT

    # Mọi dạng trả lời trực tiếp có sẵn answer_type đều đi passthrough qua methods.py:204
    # (bỏ qua normalize_metric_for_eval và normalize_period_label), nên A có rủi ro lệch nhãn ở cả 5 dạng:
    for payload, expected in [
        (
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue_yoy_delta",
                "ticker": "SYN_A",
                "period": "2024Q4",
                "value": 100.0,
                "unit": "VND",
            },
            ("net_revenue_yoy_delta", "2024Q4"),
        ),
        (
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue_ttm",
                "ticker": "SYN_A",
                "period": "2024Q4",
                "value": 400.0,
                "unit": "VND",
            },
            ("net_revenue_ttm", "2024Q4"),
        ),
        (
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "gross_margin_ytd_yoy_pp",
                "ticker": "SYN_A",
                "period": "FY2024",
                "value": -0.00167,
                "unit": "pp",
            },
            ("gross_margin_ytd_yoy_pp", "FY2024"),
        ),
        (
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "total_assets",
                "ticker": "SYN_A",
                "period": "2024Q4",
                "value": 1000.0,
                "unit": "VND",
            },
            ("total_assets", "2024Q4"),
        ),
        (
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "liabilities_to_equity",
                "ticker": "SYN_A",
                "period": "FY2024",
                "value": 1.5,
                "unit": "times",
            },
            ("liabilities_to_equity", "FY2024"),
        ),
    ]:
        out = _normalize_semantic_payload(
            payload,
            question_id="SYN_A_PASSTHROUGH",
            question_date="2026-11-29",
            pipeline_name="A",
        )
        assert validate_output_contract(out) == []
        assert (out["metric"], out["period"]) == expected


def test_bank_candidate_tokens_match_frozen_labels() -> None:
    assert candidate_token("bank_nii") == "net_interest_income"
    assert candidate_token("bank_toi") == "total_operating_income"
    assert candidate_token("bank_interest_income") == "bank_interest_income"
