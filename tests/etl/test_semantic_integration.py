"""Integration tests proving TV1 ETL outputs load into TV2 FactStore and Semantic Layer."""

from __future__ import annotations

from pathlib import Path

from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_etl import derive_single_quarter_from_ytd, load_vn30_reference
from fin_assistant.etl.schema import FactFinancialRecord, records_to_dataframe
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.semantic.api import get_metric
from fin_assistant.semantic.result import Status, WarnCode

ROOT = Path(__file__).resolve().parents[2]


def _make_record(
    *,
    ticker: str,
    entity_group: str,
    statement_type: str,
    item_code: str,
    item_name_vi: str,
    item_type: str,
    fiscal_year: int,
    fiscal_quarter: int,
    period_type: str,
    value: float,
    as_of_date: str,
    report_version: str = "original",
) -> FactFinancialRecord:
    q_end_map = {
        0: (f"{fiscal_year}-01-01", f"{fiscal_year}-12-31"),
        1: (f"{fiscal_year}-01-01", f"{fiscal_year}-03-31"),
        2: (f"{fiscal_year}-04-01", f"{fiscal_year}-06-30"),
        3: (f"{fiscal_year}-07-01", f"{fiscal_year}-09-30"),
        4: (f"{fiscal_year}-10-01", f"{fiscal_year}-12-31"),
    }
    p_start, p_end = q_end_map[fiscal_quarter]
    return FactFinancialRecord(
        ticker=ticker,
        entity_group=entity_group,
        statement_type=statement_type,
        item_code=item_code,
        item_name_vi=item_name_vi,
        item_type=item_type,
        fiscal_year=fiscal_year,
        fiscal_quarter=fiscal_quarter,
        period_type=period_type,
        period_start=p_start,
        period_end=p_end,
        value=value,
        unit="VND",
        consolidation_scope="consolidated",
        as_of_date=as_of_date,
        report_version=report_version,
        is_restated=False,
        source_report_id=f"{ticker}_{fiscal_year}Q{fiscal_quarter}",
        source_ref=f"{ticker}_{fiscal_year}Q{fiscal_quarter}.pdf#p1",
    )


def test_tv1_to_tv2_fact_store_and_semantic_metrics() -> None:
    vn30 = load_vn30_reference(ROOT / "data/reference/vn30_constituents_2026-11-27.csv")

    records: list[FactFinancialRecord] = []
    # FPT: 2023 Q4 + 2024 YTD Q1..Q3 + FY2024 (derives Q1..Q4 single quarters)
    # Plus equity_parent & net_income_parent for ROE_TTM at 2024Q4
    records.append(
        _make_record(
            ticker="FPT",
            entity_group="non_financial",
            statement_type="IS",
            item_code="net_revenue",
            item_name_vi="Doanh thu thuần",
            item_type="flow",
            fiscal_year=2023,
            fiscal_quarter=4,
            period_type="Q",
            value=14_690_000_000_000.0,
            as_of_date="2024-01-25",
        )
    )
    ytd_fpt_rev = [
        (1, "YTD", 14_093_000_000_000.0, "2024-04-25", "original"),
        (2, "YTD", 29_338_000_000_000.0, "2024-08-14", "reviewed"),
        (3, "YTD", 45_241_000_000_000.0, "2024-10-25", "original"),
        (0, "FY", 62_849_000_000_000.0, "2025-03-25", "audited"),
    ]
    for q, pt, val, aod, ver in ytd_fpt_rev:
        records.append(
            _make_record(
                ticker="FPT",
                entity_group="non_financial",
                statement_type="IS",
                item_code="net_revenue",
                item_name_vi="Doanh thu thuần",
                item_type="flow",
                fiscal_year=2024,
                fiscal_quarter=q,
                period_type=pt,
                value=val,
                as_of_date=aod,
                report_version=ver,
            )
        )

    for q, val, aod in (
        (1, 1_798_000_000_000.0, "2024-04-25"),
        (2, 1_874_000_000_000.0, "2024-08-14"),
        (3, 2_089_000_000_000.0, "2024-10-25"),
        (4, 2_089_000_000_000.0, "2025-01-24"),
    ):
        records.append(
            _make_record(
                ticker="FPT",
                entity_group="non_financial",
                statement_type="IS",
                item_code="net_income_parent",
                item_name_vi="LNST cổ đông công ty mẹ",
                item_type="flow",
                fiscal_year=2024,
                fiscal_quarter=q,
                period_type="Q",
                value=val,
                as_of_date=aod,
            )
        )

    for fy, q, val, aod in (
        (2023, 4, 25_000_000_000_000.0, "2024-01-25"),
        (2024, 4, 30_000_000_000_000.0, "2025-01-24"),
    ):
        records.append(
            _make_record(
                ticker="FPT",
                entity_group="non_financial",
                statement_type="BS",
                item_code="equity_parent",
                item_name_vi="VCSH cổ đông mẹ",
                item_type="stock",
                fiscal_year=fy,
                fiscal_quarter=q,
                period_type="Q",
                value=val,
                as_of_date=aod,
            )
        )

    # VCB: bank group with NII, no net_revenue
    records.append(
        _make_record(
            ticker="VCB",
            entity_group="bank",
            statement_type="IS",
            item_code="net_interest_income",
            item_name_vi="Thu nhập lãi thuần",
            item_type="flow",
            fiscal_year=2024,
            fiscal_quarter=4,
            period_type="Q",
            value=14_000_000_000_000.0,
            as_of_date="2025-01-30",
        )
    )

    df_tv1 = derive_single_quarter_from_ytd(records_to_dataframe(records))
    store = build_fact_store(df_tv1, vn30, keep_only=True, tickers=["FPT", "HPG", "MWG", "VCB", "TCB"])

    # 1. Quarterly revenue YoY derived from YTD/FY
    res_yoy = get_metric(store, "net_revenue", "FPT", period="2024Q4", transform="yoy", as_of="2025-04-01")
    assert res_yoy.status == Status.OK
    expected_q4_rev = 62_849_000_000_000.0 - 45_241_000_000_000.0
    expected_yoy = (expected_q4_rev / 14_690_000_000_000.0) - 1.0
    assert abs(res_yoy.value - expected_yoy) < 1e-9

    # 2. ROE TTM works directly on TV1-adapted facts
    res_roe = get_metric(store, "roe_ttm", "FPT", period="2024Q4", as_of="2025-04-01")
    assert res_roe.status == Status.OK
    expected_roe = (1_798 + 1_874 + 2_089 + 2_089) / ((25_000 + 30_000) / 2.0)
    assert abs(res_roe.value - expected_roe) < 1e-9

    # 3. Bank "net_revenue" triggers clarification via B0System
    b0 = B0System(store)
    b0_out = b0.answer("Doanh thu thuần quý 4/2024 của VCB là bao nhiêu?", question_date="2025-04-01")
    assert b0_out.result is not None
    assert b0_out.result.status == Status.NEEDS_CLARIFICATION
    assert any(w.code == WarnCode.BANK_NO_NET_REVENUE for w in b0_out.result.warnings)
