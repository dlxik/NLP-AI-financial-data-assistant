"""Kiểm chứng bằng chứng TV4 nạp được vào FactStore TV2 qua adapter của TV1."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_snapshot import (
    ROOT,
    build_pilot_fact_dataframe,
    load_reference_tables,
)
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.semantic import Status, WarnCode, get_metric

AS_OF = "2026-11-22"


@pytest.fixture(scope="module")
def pilot_df() -> pd.DataFrame:
    cells, sources, vn30 = load_reference_tables()
    return build_pilot_fact_dataframe(cells, sources, vn30)


@pytest.fixture(scope="module")
def pilot_store(pilot_df: pd.DataFrame):
    vn30 = load_reference_tables()[2]
    return build_fact_store(pilot_df, vn30, keep_only=True,
                            tickers=["FPT", "HPG", "MWG", "TCB", "VCB"])


@pytest.fixture(scope="module")
def gold() -> list[dict]:
    return json.loads((ROOT / "benchmark/phase1/pilot_gold.json").read_text(encoding="utf-8"))


def test_committed_reference_matches_source_cells(pilot_df: pd.DataFrame) -> None:
    stored = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    stored["derived_from"] = stored["derived_from"].fillna("")
    # Default relative tolerance hid a 500 VND stale HPG cell after Gold correction.
    pd.testing.assert_frame_equal(pilot_df, stored, check_dtype=False, check_exact=True)
    assert len(pilot_df) == 27
    assert set(pilot_df["ticker"]) == {"FPT", "HPG", "MWG", "TCB", "VCB"}


def test_pilot_snapshot_loads_into_fact_store(pilot_store, pilot_df: pd.DataFrame) -> None:
    assert pilot_store.tickers() == ["FPT", "HPG", "MWG", "TCB", "VCB"]
    assert pilot_store.group_of("MWG") == "non_financial"
    assert pilot_store.group_of("TCB") == "bank"
    assert pilot_store.group_of("VCB") == "bank"
    # Mọi ô đều truy vết được về file/trang/dòng của PDF nguồn đã đối chiếu hash.
    assert pilot_df["source_ref"].str.contains(r"\.pdf#page=\d+;row=", regex=True).all()


def test_roe_total_matches_tv4_gold(pilot_store, gold: list[dict]) -> None:
    rows = [r for case in gold for r in case.get("rows", []) if r["metric"] == "roe_total"]
    assert len(rows) == 7
    for row in rows:
        result = get_metric(pilot_store, "roe_total", row["ticker"], "2024Q4", as_of=AS_OF)
        assert result.status is Status.OK, (row["ticker"], result.warnings)
        assert result.value == pytest.approx(row["value"] / 100, abs=1e-8)
        assert {i.item_code for i in result.inputs} == {"IS.NPAT", "BS.EQUITY_TOTAL"}


def test_net_revenue_quarter_and_ytd_match_tv4_gold(pilot_store, gold: list[dict]) -> None:
    checked = 0
    for case in gold:
        for row in case.get("rows", []):
            if row["metric"] == "net_revenue" and row["period"] in ("2024Q4", "FY2024"):
                transform = "ytd" if row["period"] == "FY2024" else None
                result = get_metric(pilot_store, "net_revenue", row["ticker"], "2024Q4",
                                    transform=transform, as_of=AS_OF)
                assert result.status is Status.OK
                assert result.value == pytest.approx(row["value"], abs=1, rel=0)
                checked += 1
            elif row["metric"] == "net_revenue_yoy":
                transform = "ytd_yoy" if row["period"] == "FY2024" else "yoy"
                result = get_metric(pilot_store, "net_revenue", row["ticker"], "2024Q4",
                                    transform=transform, as_of=AS_OF)
                assert result.status is Status.OK
                assert result.value == pytest.approx(row["value"] / 100, abs=1e-8)
                checked += 1
    assert checked == 17


def test_nine_month_revenue_can_be_rebuilt_from_committed_facts(pilot_df: pd.DataFrame, gold: list[dict]) -> None:
    """P30: 9T = FY − Q4. Snapshot pilot chỉ có 2 ô này; không tự tạo thêm ô 9T."""
    row = next(r for c in gold for r in c.get("rows", []) if r["period"] == "9M2024")
    hpg = pilot_df[pilot_df["ticker"] == "HPG"]
    fy = float(hpg.loc[(hpg["item_code"] == "net_revenue") & (hpg["period_type"] == "YTD")
                       & (hpg["fiscal_year"] == 2024), "value"].iloc[0])
    q4 = float(hpg.loc[(hpg["item_code"] == "net_revenue") & (hpg["period_type"] == "Q")
                       & (hpg["fiscal_year"] == 2024), "value"].iloc[0])
    assert fy - q4 == pytest.approx(row["value"], abs=1)


def test_bank_net_revenue_still_asks_for_clarification(pilot_store) -> None:
    for ticker in ("VCB", "TCB"):
        result = get_metric(pilot_store, "net_revenue", ticker, "2024Q4", as_of=AS_OF)
        assert result.status is Status.NEEDS_CLARIFICATION
        assert WarnCode.BANK_NO_NET_REVENUE in result.warning_codes
        assert result.inputs == ()
    b0 = B0System(pilot_store)
    answer = b0.answer("Doanh thu thuần hợp nhất của ngân hàng VCB năm 2024 là bao nhiêu?",
                       question_date=AS_OF)
    assert answer.result is not None
    assert answer.result.status is Status.NEEDS_CLARIFICATION


def test_mwg_missing_opening_equity_reports_specific_warning() -> None:
    """Khớp ca P28: thiếu VCSH đầu kỳ → báo thiếu đúng ô/kỳ, không lấy số cuối kỳ."""
    cells, sources, vn30 = load_reference_tables()
    cells = [cell for cell in cells if cell["id"] != "MWG_eq0"]
    df = build_pilot_fact_dataframe(cells, sources, vn30)
    store = build_fact_store(df, vn30, keep_only=True, tickers=["MWG"])
    result = get_metric(store, "roe_total", "MWG", "2024Q4", as_of=AS_OF)
    assert result.status is Status.MISSING_DATA
    warning = next(w for w in result.warnings if w.code is WarnCode.MISSING_INPUT)
    assert (warning.item_code, warning.period, warning.ticker) == ("BS.EQUITY_TOTAL", "Q4/2023", "MWG")
