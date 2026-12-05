"""Regression tests for benchmark/Snapshot period and version comparison."""

from __future__ import annotations

from datetime import date

from benchmark.phase2.check_snapshot import compare


def benchmark_cell(cell_id: str, key: str, period: str, value: str, version: str = "quarterly_unaudited"):
    return {
        "id": cell_id,
        "ticker": "SYN",
        "key": key,
        "period": period,
        "value_vnd": value,
        "source_ref": {
            "document_id": "SYN_Q4",
            "report_version": version,
            "page": 6,
            "cell": "20; FY2024",
        },
    }


def fact(item_code: str, value: str, *, period_type: str, item_type: str,
         fiscal_quarter: str, period_start: str, period_end: str, version: str):
    return {
        "ticker": "SYN",
        "item_code": item_code,
        "consolidation_scope": "consolidated",
        "unit": "VND",
        "period_type": period_type,
        "item_type": item_type,
        "fiscal_quarter": fiscal_quarter,
        "fiscal_year": "2024",
        "period_start": period_start,
        "period_end": period_end,
        "as_of_date": "2025-03-01",
        "value": value,
        "report_version": version,
        "source_report_id": "SYN_FY2024_AUDITED",
        "source_ref": "vci:SYN:FY2024:IS:isa5",
    }


def test_fy_flow_with_quarter_zero_is_compared_and_version_delta_is_explicit():
    cells = [benchmark_cell("SYN_gross_profit24", "gross_profit24", "FY2024", "100")]
    records = [fact(
        "gross_profit", "101", period_type="FY", item_type="flow", fiscal_quarter="0",
        period_start="2024-01-01", period_end="2024-12-31", version="audited",
    )]

    result = compare(cells, records, date(2026, 11, 29))

    assert result[0]["status"] == "version_mismatch"
    assert result[0]["benchmark_report_version"] == "quarterly_unaudited"
    assert result[0]["snapshot_observations"][0]["report_version"] == "audited"


def test_missing_direct_observation_keeps_benchmark_source_locator():
    cell = benchmark_cell("SYN_liabilities24", "liabilities24", "2024-12-31", "200")
    cell["source_ref"].update({"document_id": "SYN_FY", "report_version": "annual_audited", "page": 99,
                               "cell": "TOTAL LIABILITIES; 2024-12-31"})

    result = compare([cell], [], date(2026, 11, 29))

    assert result[0]["status"] == "no_direct_observation"
    assert result[0]["benchmark_page"] == 99
    assert result[0]["benchmark_statement_line"] == "TOTAL LIABILITIES; 2024-12-31"
