"""Quy ước ROE (chốt 30/11/2026) ở lớp hiểu câu B0, và các ca đọc kỳ dễ sai âm thầm."""

import pytest

from fin_assistant.b0 import B0Parser
from fin_assistant.semantic import Status, get_metric

QDATE = "2025-02-15"


def q(store, text, policy="default"):
    return B0Parser(store, policy=policy).parse(text, QDATE)


@pytest.mark.parametrize("question", [
    "ROE của AAA quý 3/2024",
    "Tỷ suất lợi nhuận trên vốn chủ sở hữu của AAA quý 3/2024",
    "ROE của AAA quý 3/2024 tính trên LNST cổ đông công ty mẹ",
    "ROE của AAA quý 3/2024, không gồm lợi ích không kiểm soát",
])
def test_plain_or_parent_roe_uses_official_roe_ttm(store, question):
    res = q(store, question)
    assert res.query is not None, res.reason
    assert res.query.metric == "roe_ttm"


@pytest.mark.parametrize("question", [
    "ROE TTM của AAA quý 3/2024 gồm lợi ích không kiểm soát",
    "Tính ROE của AAA quý 3/2024: tổng LNST chia bình quân tổng vốn chủ sở hữu",
    "ROE AAA quý 3/2024 bằng tổng LNST 4 quý chia bình quân tổng vốn chủ đầu/cuối kỳ (đều gồm lợi ích không kiểm soát)",
])
def test_explicit_total_basis_uses_roe_total(store, question):
    res = q(store, question)
    assert res.query is not None, res.reason
    assert res.query.metric == "roe_total"
    assert any("cơ sở tổng" in a for a in res.assumptions)


def test_roe_formula_clause_is_not_counted_as_extra_metrics(store):
    """'LNST … chia … vốn chủ' là định nghĩa ROE, không phải câu hỏi về LNST và VCSH."""
    res = q(store, "Tính ROE của AAA quý 3/2024 bằng tổng LNST chia bình quân tổng vốn chủ sở hữu")
    assert res.status is None and res.query is not None
    assert res.query.op == "lookup" and res.query.tickers == ("AAA",)


def test_default_roe_basis_is_disclosed(store):
    res = q(store, "ROE của AAA quý 3/2024")
    assert any("cổ đông công ty mẹ" in a and "không gồm lợi ích" in a for a in res.assumptions)


def test_conflicting_roe_basis_asks_for_clarification(store):
    for policy in ("default", "clarify"):
        res = q(store, "ROE của AAA quý 3/2024 theo LNST cổ đông công ty mẹ và tổng vốn chủ sở hữu", policy)
        assert res.query is None and res.status is Status.NEEDS_CLARIFICATION
        assert set(res.candidates) == {"roe_ttm", "roe_total"}


def test_roe_total_and_roe_ttm_are_different_numbers(store):
    total = get_metric(store, "roe_total", "AAA", "2024Q3", as_of=QDATE)
    parent = get_metric(store, "roe_ttm", "AAA", "2024Q3", as_of=QDATE)
    assert total.status is Status.OK and parent.status is Status.OK
    assert total.value != pytest.approx(parent.value)
    assert {i.item_code for i in total.inputs} == {"IS.NPAT", "BS.EQUITY_TOTAL"}


# --- "bản BCTC quý IV" là tài liệu nguồn, không phải kỳ được hỏi ------------------
def test_source_document_quarter_does_not_override_full_year(store):
    res = q(store, "Doanh thu thuần cả năm 2024 của AAA tăng trưởng bao nhiêu phần trăm so với cả năm 2023, "
                   "theo bản BCTC quý IV?")
    assert res.query is not None, res.reason
    assert (res.query.period, res.query.transform) == ("2024Q4", "ytd_yoy")


def test_source_document_quarter_kept_when_it_is_the_only_period(store):
    res = q(store, "Doanh thu thuần của AAA theo bản BCTC quý 3")
    assert res.query is not None and res.query.period.endswith("Q3")


def test_report_with_year_is_still_a_period(store):
    res = q(store, "Doanh thu thuần của AAA theo BCTC quý 3/2024")
    assert res.query is not None and res.query.period == "2024Q3"


# --- chênh lệch tuyệt đối: từ chối thay vì trả % (tránh lỗi âm thầm) ----------------
def test_absolute_change_in_currency_is_refused_not_answered_as_percent(store):
    res = q(store, "Doanh thu thuần AAA quý 3/2024 tăng bao nhiêu VND so với quý 3/2023?")
    assert res.query is None and res.status is Status.NOT_APPLICABLE
    assert "tuyệt đối" in res.reason
