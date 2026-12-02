"""Nhãn kỳ theo Output Contract và quy tắc lũy kế n tháng = cả năm − các quý sau."""

import pandas as pd
import pytest

from fin_assistant.semantic import FactStore, Period, Status, WarnCode, get_metric
from fin_assistant.semantic.labels import (
    answer_period_label,
    candidate_token,
    contract_metric,
    input_period_label,
    warning_period_label,
)
from tests.semantic.conftest import B, fact


@pytest.mark.parametrize("metric, transform, expected", [
    ("net_revenue", None, "net_revenue"),
    ("net_revenue", "ytd", "net_revenue"),
    ("net_revenue", "ytd_yoy", "net_revenue_yoy"),
    ("net_revenue", "qoq", "net_revenue_qoq"),
    ("gross_margin", "yoy_pp", "gross_margin_yoy_pp"),
    ("roe_total", None, "roe_total"),
])
def test_contract_metric_drops_window(metric, transform, expected):
    assert contract_metric(metric, transform) == expected


@pytest.mark.parametrize("metric, period, window, expected", [
    ("net_revenue", Period(2024, 4), "q", "2024Q4"),
    ("net_revenue", Period(2024, 4), "ytd", "FY2024"),
    ("net_revenue", Period(2024, 3), "ytd", "9M2024"),
    ("net_revenue", Period(2024, 2), "ttm", "TTM@2024-06-30"),
    ("roe_total", Period(2024, 4), "q", "TTM@2024-12-31"),
    ("roe_ttm", Period(2024, 3), "q", "TTM@2024-09-30"),
    ("equity_parent", Period(2023, 4), "q", "2023-12-31"),
    ("liabilities_to_equity", Period(2024, 2), "q", "2024-06-30"),
])
def test_answer_period_label(metric, period, window, expected):
    assert answer_period_label(metric, period, window) == expected


def test_input_and_warning_labels():
    assert input_period_label("IS.NET_REVENUE", "YTD Q4/2024") == "FY2024"
    assert input_period_label("IS.NET_REVENUE", "Q4/2024") == "2024Q4"
    assert input_period_label("BS.EQUITY_TOTAL", "Q4/2023") == "2023-12-31"
    # thiếu ô quý → nhãn quý, kể cả khi câu hỏi là TTM / lũy kế
    assert warning_period_label("Q1/2024", code="missing_input", item_code="IS.NPAT_PARENT",
                                metric="roe_ttm") == "2024Q1"
    # thiếu ô số dư → ngày cuối kỳ (khớp Gold P28)
    assert warning_period_label("Q4/2023", code="missing_input", item_code="BS.EQUITY_TOTAL",
                                metric="roe_total") == "2023-12-31"
    # cảnh báo cấp phép tính → theo cửa sổ của câu hỏi (khớp Gold P18/P19)
    assert warning_period_label("Q4/2024", code="bank_no_net_revenue", item_code="IS.NET_REVENUE",
                                metric="net_revenue", window="ytd") == "FY2024"
    assert warning_period_label(None, code="mixed_periods", item_code=None, metric="net_revenue") is None


def test_candidate_tokens_use_shared_item_vocabulary():
    assert candidate_token("bank_nii") == "net_interest_income"
    assert candidate_token("bank_toi") == "total_operating_income"
    assert candidate_token("roe_total") == "roe_total"


# --- lũy kế n tháng suy từ cả năm ------------------------------------------------
def _store(rows):
    return FactStore(pd.DataFrame(rows), pd.DataFrame([{"ticker": "ZZZ", "group": "non_financial"}]))


FY = dict(period_type="YTD", as_of="2025-03-01")


def test_nine_months_from_full_year_minus_q4():
    store = _store([fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 1000, **FY),
                    fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 280, as_of="2025-01-30")])
    r = get_metric(store, "net_revenue", "ZZZ", "2024Q3", transform="ytd", as_of="2025-03-15")
    assert r.status is Status.OK and r.value == pytest.approx(720 * B)
    assert [i.period for i in r.inputs] == ["YTD Q4/2024", "Q4/2024"]
    derived = [w for w in r.warnings if w.code is WarnCode.DERIVED_VALUE]
    assert derived and derived[0].severity == "info" and derived[0].period == "Q3/2024"


def test_half_year_needs_every_later_quarter():
    store = _store([fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 1000, **FY),
                    fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 280, as_of="2025-01-30")])
    r = get_metric(store, "net_revenue", "ZZZ", "2024Q2", transform="ytd", as_of="2025-03-15")
    assert r.status is Status.MISSING_DATA  # thiếu Q3 → không suy được, không ngoại suy


def test_subtraction_respects_question_date():
    store = _store([fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 1000, **FY),
                    fact("ZZZ", "2024Q4", "IS.NET_REVENUE", 280, as_of="2025-01-30")])
    r = get_metric(store, "net_revenue", "ZZZ", "2024Q3", transform="ytd", as_of="2025-02-01")
    assert r.status is Status.MISSING_DATA  # BCTC năm công bố 01/03/2025 — chưa thấy tại ngày hỏi


def test_quarter_sum_still_preferred_when_quarters_exist(store):
    r = get_metric(store, "net_revenue", "AAA", "2024Q2", transform="ytd", as_of="2025-02-15")
    assert r.status is Status.OK and r.value == pytest.approx((1100 + 1210) * B)
