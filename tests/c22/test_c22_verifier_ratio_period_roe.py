"""Verifier C2.2: tử/mẫu của tỷ trọng, quý đơn lẻ và lũy kế (T6), thứ tự chia hai ROE.

Mỗi quy tắc thử cả hai chiều: kế hoạch sai phải bị bắt và kế hoạch đúng không bị chặn nhầm.
"""

from __future__ import annotations

import csv
from typing import Any

import pytest

from fin_assistant.c22 import parse_c22_response, verify_c22_response
from tests.c22.test_c22_dev27_gold_plans import ROOT, _gold_plan_for_case, _lk, _op, _plan

FY = "FY2024"
SHARE = {"division_direction_mismatch", "share_ratio_direction_mismatch"}
WINDOW = {"quarter_vs_ytd_mismatch", "flow_window_mismatch"}


def _codes(question: str, plan: dict[str, Any], ticker: str = "AAA") -> set[str]:
    return {i.code for i in verify_c22_response(question, parse_c22_response(plan), known_tickers={ticker})}


def _steps(*steps: dict[str, Any], unit: str = "VND", period: str = FY) -> dict[str, Any]:
    return _plan(list(steps), steps[-1]["step_id"], ticker="AAA", period=period, unit=unit)


def _lookup(period: str, metric: str = "net_revenue") -> dict[str, Any]:
    return _steps(_lk("Q1", metric, "AAA", period), period=period)


def _divide(num: str, den: str, unit: str = "ratio") -> dict[str, Any]:
    kind = "ratio" if num.startswith("roe") else "VND"
    return _steps(_lk("Q1", num, "AAA", FY, kind), _lk("Q2", den, "AAA", FY, kind), _op("Q3", "divide", "Q1", "Q2", unit), unit=unit)


# --- Tỷ trọng -------------------------------------------------------------------
@pytest.mark.parametrize(("question", "part", "whole"), [
    ("Tỷ trọng nợ phải trả trong tổng tài sản của AAA năm 2024?", "total_liabilities", "total_assets"),
    ("Vốn chủ sở hữu chiếm tỷ trọng bao nhiêu trong tổng tài sản của AAA năm 2024?", "equity_total", "total_assets"),
    ("Tỷ trọng lợi nhuận gộp trong doanh thu thuần của AAA năm 2024?", "gross_profit", "net_revenue"),
    ("Nợ phải trả của AAA năm 2024 chiếm bao nhiêu % tổng tài sản?", "total_liabilities", "total_assets"),
    ("Tỷ trọng LNST cổ đông mẹ trong LNST hợp nhất của AAA năm 2024?", "npat_parent", "npat"),
])
def test_share_direction(question: str, part: str, whole: str) -> None:
    assert _codes(question, _divide(part, whole)) == set()
    assert len(_codes(question, _divide(whole, part)) & SHARE) == 1


def test_share_of_nci_profit() -> None:
    question = "Tỷ trọng LNST của cổ đông không kiểm soát trong LNST hợp nhất của AAA năm 2024?"

    def plan(num: str, den: str) -> dict[str, Any]:
        return _steps(_lk("Q1", "npat", "AAA", FY), _lk("Q2", "npat_parent", "AAA", FY), _op("Q3", "subtract", "Q1", "Q2", "VND"),
                      _op("Q4", "divide", num, den, "ratio"), unit="ratio")

    assert _codes(question, plan("Q3", "Q1")) == set()
    assert _codes(question, plan("Q1", "Q3")) == {"share_ratio_direction_mismatch"}


def test_whole_over_part_is_allowed_when_asked() -> None:
    assert _codes("Tỷ lệ tổng tài sản trên vốn chủ sở hữu của AAA năm 2024?", _divide("total_assets", "equity_total")) == set()
    assert _codes("LNST hợp nhất gấp mấy lần LNST mẹ của AAA năm 2024?", _divide("npat", "npat_parent", "times")) == set()


@pytest.mark.parametrize("question", [
    "Tính tỷ trọng LNST mẹ trong tổng LNST hợp nhất cộng dồn hai năm 2023 và 2024 của AAA theo tỷ lệ.",
    "Gộp cả 2023 và 2024 của AAA thành một kỳ, bao nhiêu phần trăm lợi nhuận sau thuế hợp nhất thuộc cổ đông mẹ?",
])
def test_pooled_share_of_two_years(question: str) -> None:
    cells = [_lk("P1", "npat_parent", "AAA", FY), _lk("P2", "npat_parent", "AAA", "FY2023"), _lk("T1", "npat", "AAA", FY), _lk("T2", "npat", "AAA", "FY2023")]
    sums = [_op("P", "add", "P1", "P2", "VND"), _op("T", "add", "T1", "T2", "VND")]
    yearly = [_op("R1", "divide", "P1", "T1", "ratio"), _op("R2", "divide", "P2", "T2", "ratio")]
    assert _codes(question, _steps(*cells, *sums, _op("R", "divide", "P", "T", "ratio"), unit="ratio")) == set()
    assert _codes(question, _steps(*cells, *sums, _op("R", "divide", "T", "P", "ratio"), unit="ratio")) & SHARE
    averaged = _steps(*cells, *yearly, _op("R", "avg", "R1", "R2", "ratio"), unit="ratio")
    assert _codes(question, averaged) == {"pooled_ratio_mismatch"}
    # Hỏi đúng trung bình của các tỷ trọng thì hợp lệ.
    assert _codes("Trung bình cộng tỷ trọng LNST mẹ trong LNST hợp nhất của AAA hai năm 2023 và 2024?", averaged) == set()


# --- Quý đơn lẻ và lũy kế (T6) ----------------------------------------------------
@pytest.mark.parametrize(("question", "good", "bad"), [
    ("Doanh thu thuần lũy kế 9 tháng 2024 của AAA?", "9M2024", ["2024Q3", "6M2024", "FY2024"]),
    ("Doanh thu thuần cộng dồn 9 tháng 2024 của AAA?", "9M2024", ["2024Q3", "6M2024", "FY2024"]),
    ("Doanh thu thuần 9 tháng đầu năm 2024 của AAA?", "9M2024", ["2024Q3", "FY2024"]),
    ("Doanh thu thuần chín tháng đầu năm 2024 của AAA?", "9M2024", ["2024Q3"]),
    ("Doanh thu thuần lũy kế đến hết quý 3/2024 của AAA?", "9M2024", ["2024Q3", "6M2024"]),
    ("Doanh thu thuần từ đầu năm đến 30/9/2024 của AAA?", "9M2024", ["2024Q3"]),
    ("Doanh thu thuần lũy kế quý 2/2024 của AAA?", "6M2024", ["2024Q2"]),
    ("Doanh thu thuần cả năm 2024 của AAA?", "FY2024", ["2024Q4", "9M2024"]),
    ("Doanh thu thuần riêng quý 4/2024 của AAA?", "2024Q4", ["FY2024", "9M2024"]),
    ("Doanh thu thuần Q3/2024 của AAA?", "2024Q3", ["9M2024", "FY2024", "2024Q2"]),
    ("Doanh thu thuần 9M2024 của AAA?", "9M2024", ["2024Q3", "6M2024"]),
])
def test_quarter_and_cumulative_windows(question: str, good: str, bad: list[str]) -> None:
    assert _codes(question, _lookup(good)) == set()
    for period in bad:
        assert len(_codes(question, _lookup(period)) & WINDOW) == 1, period


@pytest.mark.parametrize(("question", "period"), [
    ("Doanh thu thuần 3 tháng cuối năm 2024 của AAA?", "2024Q4"),
    ("Doanh thu thuần quý kết thúc ngày 30 tháng 9 năm 2024 của AAA?", "2024Q3"),
    ("Doanh thu thuần 12 tháng gần nhất đến quý 3/2024 của AAA?", "TTM@2024-09-30"),
    ("Doanh thu thuần của AAA năm 2024?", "FY2024"),
    ("Doanh thu thuần từ quý 1 đến quý 3/2024 của AAA?", "2024Q2"),
    ("Doanh thu thuần quý 3/2024 của AAA so với quý trước?", "2024Q2"),
])
def test_other_period_wording_is_not_blocked(question: str, period: str) -> None:
    assert _codes(question, _lookup(period)) == set()


def test_balance_at_quarter_end_with_cumulative_flow() -> None:
    plan = _steps(_lk("Q1", "npat", "AAA", "9M2024"), _lk("Q2", "total_assets", "AAA", "2024Q3"), _op("Q3", "divide", "Q1", "Q2", "ratio"),
                  unit="ratio", period="9M2024")
    assert _codes("LNST lũy kế 9 tháng 2024 chia cho tổng tài sản cuối kỳ của AAA?", plan) == set()


def test_deriving_one_window_from_others() -> None:
    quarters = _steps(_lk("Q1", "net_revenue", "AAA", "2024Q1"), _lk("Q2", "net_revenue", "AAA", "2024Q2"), _lk("Q3", "net_revenue", "AAA", "2024Q3"),
                      _op("Q4", "add", "Q1", "Q2", "VND"), _op("Q5", "add", "Q4", "Q3", "VND"), period="9M2024")
    assert _codes("Doanh thu thuần 9 tháng đầu năm 2024 của AAA?", quarters) == set()
    minus = _steps(_lk("Q1", "net_revenue", "AAA", "9M2024"), _lk("Q2", "net_revenue", "AAA", "6M2024"), _op("Q3", "subtract", "Q1", "Q2", "VND"), period="2024Q3")
    assert _codes("Doanh thu thuần riêng quý 3/2024 của AAA?", minus) == set()


def test_quarter_share_of_full_year() -> None:
    plan = _steps(_lk("Q1", "net_revenue", "AAA", "2024Q4"), _lk("Q2", "net_revenue", "AAA", FY), _op("Q3", "divide", "Q1", "Q2", "ratio"), unit="ratio")
    for whole in ("cả năm 2024", "năm 2024"):
        assert _codes(f"Doanh thu thuần quý 4/2024 của AAA chiếm bao nhiêu phần trăm {whole}?", plan) == set()


# --- Thứ tự chia hai ROE ------------------------------------------------------------
@pytest.mark.parametrize(("question", "num", "den"), [
    ("ROE toàn bộ của AAA năm 2024 gấp mấy lần ROE mẹ?", "roe_total", "roe_ttm"),
    ("ROE của toàn tập đoàn AAA năm 2024 gấp mấy lần ROE của cổ đông mẹ?", "roe_total", "roe_ttm"),
    ("ROE tổng của AAA năm 2024 gấp mấy lần ROE công ty mẹ?", "roe_total", "roe_ttm"),
    ("So với ROE mẹ, ROE toàn bộ của AAA năm 2024 gấp mấy lần?", "roe_total", "roe_ttm"),
    ("Lấy ROE mẹ của AAA năm 2024 làm mẫu số, ROE toàn bộ gấp mấy lần?", "roe_total", "roe_ttm"),
    ("Nếu coi ROE mẹ của AAA năm 2024 là một lần thì ROE toàn bộ là bao nhiêu lần?", "roe_total", "roe_ttm"),
    ("ROE toàn bộ của AAA năm 2024 gấp bao nhiêu lần nếu ROE mẹ là một lần?", "roe_total", "roe_ttm"),
    ("Có ROE toàn bộ và ROE mẹ của AAA năm 2024. ROE mẹ gấp mấy lần ROE toàn bộ?", "roe_ttm", "roe_total"),
    ("ROE mẹ của AAA năm 2024 gấp mấy lần ROE toàn bộ, vốn bình quân làm mẫu số của từng ROE?", "roe_ttm", "roe_total"),
])
def test_roe_order(question: str, num: str, den: str) -> None:
    assert _codes(question, _divide(num, den, "times")) == set()
    assert _codes(question, _divide(den, num, "times")) & {"roe_scope_order_mismatch", "division_direction_mismatch"}


# --- Bộ diễn đạt khác của 27 câu Dev --------------------------------------------------
def _dev27() -> list[Any]:
    base = ROOT / "benchmark/dev/phase4"
    with (base / "tasks.csv").open(encoding="utf-8-sig", newline="") as fh:
        tasks = {r["id"]: r for r in csv.DictReader(fh)}
    with (base / "paraphrases-a.tsv").open(encoding="utf-8-sig", newline="") as fh:
        variants = {r["id"]: r["question"] for r in csv.DictReader(fh, delimiter="\t")}
    return [pytest.param(t, q, id=f"{i}-{n}") for i, t in tasks.items() for n, q in (("goc", t["question"]), ("a", variants[i]))]


@pytest.mark.parametrize(("task", "question"), _dev27())
def test_dev27_gold_plans_raise_no_ratio_period_or_roe_issue(task: dict[str, str], question: str) -> None:
    codes = _codes(question, _gold_plan_for_case(task["id"], task["ticker"], f"FY{task['year']}"), task["ticker"])
    assert not codes & ({"roe_scope_order_mismatch", "pooled_ratio_mismatch"} | SHARE | WINDOW)
