from datetime import date

from benchmark.phase2.check_snapshot import compare


def test_annual_flow_includes_fy_zero_and_full_year_ytd_only_before_cutoff():
    cell = {"id": "AAA_revenue24", "key": "revenue24", "ticker": "AAA",
            "period": "FY2024", "value_vnd": "100"}
    annual = {"ticker": "AAA", "item_code": "net_revenue", "item_type": "flow",
              "unit": "VND", "consolidation_scope": "consolidated", "fiscal_year": "2024",
              "fiscal_quarter": "0", "period_type": "FY", "period_start": "2024-01-01",
              "period_end": "2024-12-31", "as_of_date": "2025-03-01", "value": "100"}
    cutoff = date(2025, 4, 1)
    excluded = [
        dict(annual, period_type="Q", fiscal_quarter="4", value="25"),
        dict(annual, period_type="YTD", fiscal_quarter="3", period_end="2024-09-30", value="75"),
        dict(annual, as_of_date="2025-05-01", value="105"),
    ]
    for eligible in [annual, dict(annual, period_type="YTD", fiscal_quarter="4")]:
        assert compare([cell], [eligible, *excluded], cutoff)[0]["status"] == "equal"
    assert compare([cell], excluded, cutoff)[0]["status"] == "after_question_date"
