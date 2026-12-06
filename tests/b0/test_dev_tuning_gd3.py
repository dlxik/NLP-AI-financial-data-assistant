"""Tinh chỉnh B0 trên tập Dev GĐ2 (GĐ3, TV2) — mỗi test gắn với một lỗi Dev đã quan sát."""

import pytest

from fin_assistant.b0 import B0Parser, B0System
from fin_assistant.devset import DevStores, synthetic_facts, companies_for
from fin_assistant.semantic import FactStore, Period, Status, WarnCode

from .conftest import QDATE


def _syn_store(qid, inputs):
    facts = synthetic_facts(qid, inputs)
    return FactStore(facts, companies_for(set(facts["ticker"]) | {inputs.get("ticker", "SYN_A")}))


def test_synthetic_ticker_with_underscore_is_one_ticker():
    store = _syn_store("D201", {"ticker": "SYN_A", "Q1": 1e11, "Q2": 1.2e11, "Q3": 1.8e11, "year": 2024})
    q = B0Parser(store).parse("[Bảng giả lập; đơn vị tiền VND] Doanh thu riêng Q3/2024 của SYN_A là bao nhiêu?",
                              "2026-11-29").query
    assert q is not None and q.tickers == ("SYN_A",) and q.period == "2024Q3" and q.transform is None


def test_guard_clause_is_not_a_screen_condition():
    inputs = {"ticker": "SYN_E", "period": "2024Q4", "basis": "parent_shareholders",
              "npat_quarters": [-5e9] * 4, "equity_start": -1e11, "equity_end": -1e11}
    b0 = B0System(_syn_store("D210", inputs))
    ans = b0.answer("[Bảng giả lập; đơn vị tiền VND] Tính ROE TTM cuối 2024 của SYN_E, dùng LNST và vốn chủ "
                    "cổ đông mẹ, bình quân đầu/cuối kỳ; chặn khi có điểm vốn chủ <=0.", "2026-11-29")
    assert ans.query.op == "lookup" and ans.query.cmp is None
    assert ans.status is Status.NOT_MEANINGFUL
    periods = {w.period for w in ans.result.warnings if w.code is WarnCode.NEGATIVE_EQUITY}
    assert periods == {"Q4/2023", "Q4/2024"}  # một cảnh báo cho mỗi điểm vốn chủ ≤ 0


def test_single_quarter_beats_generic_cumulative_word():
    """D217: hỏi quý riêng; không có dòng quý → báo thiếu, không trả số lũy kế 9 tháng (lỗi âm thầm cũ)."""
    store = _syn_store("D217", {"ticker": "SYN_G", "YTD6M": 2.4e11, "YTD9M": 3.9e11, "item_type": "flow"})
    ans = B0System(store).answer("[Bảng giả lập; đơn vị tiền VND] Tính doanh thu riêng Q3/2024 của SYN_G từ hai "
                                 "số lũy kế.", "2026-11-29")
    assert ans.query.transform is None and ans.query.period == "2024Q3"
    assert ans.status is Status.MISSING_DATA


def test_explicit_months_still_beat_single_quarter_mention(store):
    q = B0Parser(store).parse("Doanh thu 9 tháng đầu năm 2024 của AAA bằng cả năm trừ riêng quý IV", QDATE).query
    assert q.transform == "ytd" and q.period == "2024Q3"


@pytest.mark.parametrize("text, period", [("30/09/2024", "2024Q3"), ("30-06-2024", "2024Q2"),
                                          ("31/03/2024", "2024Q1")])
def test_quarter_end_date(store, text, period):
    q = B0Parser(store).parse(f"Tổng tài sản AAA tại {text} là bao nhiêu?", QDATE).query
    assert q.period == period and q.transform is None


def test_year_end_date_keeps_year_rule(store):
    q = B0Parser(store).parse("Tổng tài sản AAA tại 31/12/2023 là bao nhiêu?", QDATE).query
    assert q.period == "2023Q4"


def test_non_quarter_end_date_abstains(store):
    res = B0Parser(store).parse("Tổng tài sản AAA tại 30/03/2024 là bao nhiêu?", QDATE)
    assert res.query is None and res.status is Status.NOT_APPLICABLE and "cuối quý" in res.reason


def test_roe_clarification_topic_is_configurable(store):
    question = "ROE của AAA là bao nhiêu?"
    assert B0Parser(store).parse(question, QDATE).clarification_metric == "roe_ttm"
    pilot = B0Parser(store, roe_clarification_metric="roe_total")
    assert pilot.parse(question, QDATE).clarification_metric == "roe_total"
    with pytest.raises(ValueError):
        B0Parser(store, roe_clarification_metric="roa_ttm")


def test_dev_source_table_builds_store():
    cells = [{"ticker": "FPT", "key": "revenue24", "value_vnd": "100", "source_ref": {"document_id": "FPT_Q4"}},
             {"ticker": "FPT", "key": "equity23", "value_vnd": "50", "source_ref": {"document_id": "FPT_Q4"}}]
    store = DevStores(cells).real
    assert store.lookup("FPT", "IS.NET_REVENUE", Period(2024, 4), period_type="YTD").value == 100
    assert store.lookup("FPT", "BS.EQUITY_TOTAL", Period(2023, 4)).value == 50
