"""Dựng bảng `fact_financials` từ 27 ô bằng chứng đã chép tay của TV4.

Bộ mã pilot chốt 30/11/2026: ``FPT, HPG, MWG, VCB, TCB`` (TV4 đã đổi Gold theo bộ này).
Bảng 27 dòng là bằng chứng pilot, dùng để kiểm chứng đường TV1 → TV2 trên dữ liệu thật;
không phải Snapshot 5 năm của GĐ2 và không thay đổi Gold của TV4.
Xem ``docs/data/tv1_pilot_handoff.md``.
"""

from __future__ import annotations

import argparse
import calendar
from datetime import date
import json
from pathlib import Path
import re

import pandas as pd

from .pilot_etl import DEFAULT_VN30_PATH, export_snapshot, load_vn30_reference
from .schema import (
    PILOT_ITEM_CATALOG,
    FactFinancialRecord,
    records_to_dataframe,
    validate_fact_dataframe,
)

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CELLS = ROOT / "benchmark/phase1/source_cells.json"
DEFAULT_SOURCES = ROOT / "benchmark/phase1/sources/manifest.json"
DEFAULT_REFERENCE = ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv"
DEFAULT_OUTPUT_DIR = ROOT / "data/pilot"
DEFAULT_FIXTURES = ROOT / "benchmark/phase1/input_fixtures.json"
PILOT_TICKERS = ("FPT", "HPG", "MWG", "TCB", "VCB")
DEFAULT_FIXTURE_ID = "tv4-evidence-v0.1"

# Ngày lấy bằng chứng của TV4 (cùng `question_date` của 30 câu pilot). Dùng cố định
# để file tham chiếu tạo ra lặp lại được byte-for-byte; đây là ngày công bố bảo thủ
# (không bao giờ sớm hơn ngày thực tế), tránh rò rỉ dữ liệu tương lai.
INGESTED_AT = "2026-11-22T00:00:00Z"

_ROW_RULES: tuple[tuple[re.Pattern[str], str, str, str], ...] = (
    (re.compile(r"Doanh thu thuần", re.I), "net_revenue", "IS", "flow"),
    (
        re.compile(r"Lợi nhuận sau thuế|NET PROFIT AFTER TAX|Profit after corporate income tax", re.I),
        "net_income_total", "IS", "flow",
    ),
    (re.compile(r"Vốn chủ sở hữu|OWNERS.? EQUITY|Capital and reserves", re.I),
     "equity_total", "BS", "stock"),
)

_PERIOD_Q = re.compile(r"^(?P<year>\d{4})Q(?P<q>[1-4])$", re.I)
_PERIOD_FY = re.compile(r"^FY(?P<year>\d{4})$", re.I)
_PERIOD_DATE = re.compile(r"^(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})$")
_UNIT_TO_VND = {"VND": 1.0, "million_VND": 1_000_000.0, "billion_VND": 1_000_000_000.0}


def load_reference_tables(
    cells_path: Path | str = DEFAULT_CELLS,
    sources_path: Path | str = DEFAULT_SOURCES,
    vn30_path: Path | str = DEFAULT_VN30_PATH,
) -> tuple[list[dict], dict[str, dict], pd.DataFrame]:
    """Đọc 3 bảng đầu vào: ô số, manifest PDF và danh mục VN30 đã đóng băng."""
    cells = json.loads(Path(cells_path).read_text(encoding="utf-8"))
    sources = {
        rec["id"]: rec
        for rec in json.loads(Path(sources_path).read_text(encoding="utf-8"))
    }
    return cells, sources, load_vn30_reference(vn30_path)


def _classify_row(label: str) -> tuple[str, str, str]:
    for pattern, item_code, statement_type, item_type in _ROW_RULES:
        if pattern.search(label):
            return item_code, statement_type, item_type
    raise ValueError(f"Không ánh xạ được dòng BCTC: {label!r}")


def _parse_period(period: str) -> tuple[int, int, str, str, str]:
    """Trả `(fiscal_year, fiscal_quarter, period_type, period_start, period_end)`."""
    match = _PERIOD_Q.match(period)
    if match:
        fy, q = int(match["year"]), int(match["q"])
        start_month = (q - 1) * 3 + 1
        return (
            fy, q, "Q",
            f"{fy}-{start_month:02d}-01",
            f"{fy}-{start_month + 2:02d}-{calendar.monthrange(fy, start_month + 2)[1]:02d}",
        )
    match = _PERIOD_FY.match(period)
    if match:
        fy = int(match["year"])
        return fy, 4, "YTD", f"{fy}-01-01", f"{fy}-12-31"
    match = _PERIOD_DATE.match(period)
    if match:
        d = date(int(match["year"]), int(match["month"]), int(match["day"]))
        q = (d.month - 1) // 3 + 1
        start_month = (q - 1) * 3 + 1
        return d.year, q, "Q", f"{d.year}-{start_month:02d}-01", d.isoformat()
    raise ValueError(f"Không ánh xạ được kỳ: {period!r}")


def build_pilot_fact_dataframe(
    cells: list[dict], sources: dict[str, dict], vn30: pd.DataFrame
) -> pd.DataFrame:
    """Chuẩn hóa ô số thành `fact_financials` (long format, đơn vị VND)."""
    groups = dict(zip(vn30["ticker"], vn30["entity_group"]))
    records: list[FactFinancialRecord] = []

    for cell in cells:
        report = sources[cell["report_id"]]
        ticker = str(report["ticker"]).upper()
        group = groups[ticker]
        item_code, statement_type, item_type = _classify_row(cell["row"])
        spec = PILOT_ITEM_CATALOG[(group, item_code)]
        fy, q, period_type, period_start, period_end = _parse_period(cell["period"])

        value = float(cell["value"]) * _UNIT_TO_VND[cell["unit"]]
        version_tokens = re.split(r"[^a-z0-9]+", str(report["version"]).lower())
        # "quarterly_unaudited" chứa chuỗi "audited" nhưng không phải bản kiểm toán.
        version = "audited" if "audited" in version_tokens else "original"
        # Chỉ ô được ghi rõ "(restated)" trên BCTC mới mang cờ hồi tố; bản báo cáo
        # kiểm toán năm tự thân nó không làm mọi ô trong đó là số điều chỉnh.
        is_restated = "restated" in str(cell["column"]).lower()
        as_of = report.get("publication_date") or report["retrieved_date"]
        source_ref = (
            f"{report['file']}#page={cell['pdf_page']};row={cell['row']};column={cell['column']}"
        )

        records.append(
            FactFinancialRecord(
                ticker=ticker,
                entity_group=group,
                statement_type=statement_type,
                item_code=item_code,
                item_name_vi=spec.item_name_vi,
                item_type=item_type,
                fiscal_year=fy,
                fiscal_quarter=q,
                period_type=period_type,
                period_start=period_start,
                period_end=period_end,
                value=value,
                unit="VND",
                consolidation_scope=str(report["scope"]),
                as_of_date=str(as_of),
                report_version=version,
                is_restated=is_restated,
                source_report_id=cell["report_id"],
                source_ref=source_ref,
                derived_from="",
                ingested_at=INGESTED_AT,
            ).finalize()
        )

    df = records_to_dataframe(records)
    errors = validate_fact_dataframe(df)
    if errors:
        raise ValueError(f"Pilot snapshot không hợp lệ: {errors}")
    return df.sort_values(
        ["ticker", "statement_type", "item_code", "fiscal_year", "fiscal_quarter", "period_type"]
    ).reset_index(drop=True)


def build_pilot_store(
    fixture_id: str = DEFAULT_FIXTURE_ID,
    *,
    cells_path: Path | str = DEFAULT_CELLS,
    sources_path: Path | str = DEFAULT_SOURCES,
    vn30_path: Path | str = DEFAULT_VN30_PATH,
    fixtures_path: Path | str = DEFAULT_FIXTURES,
    snapshot_facts: pd.DataFrame | None = None,
):
    """Nạp snapshot pilot của TV1 vào ``FactStore`` (TV2), chỉ với các ô mà fixture cho phép.

    Đi đúng đường bàn giao: ô nguồn → ``fact_financials`` (TV1) → ``semantic_adapter`` →
    ``FactStore``. Fixture (``benchmark/phase1/input_fixtures.json``) giới hạn ô được cấp cho
    hệ thống, vd ``withhold_mwg_opening_equity`` che VCSH đầu kỳ MWG cho ca P28.
    """
    from .semantic_adapter import build_fact_store

    fixtures = {f["id"]: f for f in json.loads(Path(fixtures_path).read_text(encoding="utf-8"))}
    if fixture_id not in fixtures:
        raise KeyError(f"Không có fixture {fixture_id!r} trong {fixtures_path}")
    allowed = set(fixtures[fixture_id]["allowed_cell_ids"])
    cells, sources, vn30 = load_reference_tables(cells_path, sources_path, vn30_path)
    unknown = allowed - {c["id"] for c in cells}
    if unknown:
        raise ValueError(f"Fixture {fixture_id!r} tham chiếu ô không có trong source_cells: {sorted(unknown)}")
    if snapshot_facts is not None and fixture_id == DEFAULT_FIXTURE_ID:
        df = snapshot_facts
    else:
        df = build_pilot_fact_dataframe([c for c in cells if c["id"] in allowed], sources, vn30)
        if snapshot_facts is not None:
            # Materialize only the permitted logical cells, from the supplied snapshot.
            # This excludes alternate versions of a withheld cell and its proxy inputs.
            keys = ["ticker", "item_code", "fiscal_year", "fiscal_quarter", "period_type", "consolidation_scope"]
            df = snapshot_facts.merge(df[keys].drop_duplicates(), how="inner", on=keys, validate="many_to_one")
    return build_fact_store(df, vn30, keep_only=True, tickers=PILOT_TICKERS)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the TV4 evidence fact_financials table")
    parser.add_argument("--cells", type=Path, default=DEFAULT_CELLS)
    parser.add_argument("--sources", type=Path, default=DEFAULT_SOURCES)
    parser.add_argument("--vn30-csv", type=Path, default=DEFAULT_VN30_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--no-reference", action="store_true", help="Không ghi file CSV tham chiếu trong repo")
    args = parser.parse_args()

    cells, sources, vn30 = load_reference_tables(args.cells, args.sources, args.vn30_csv)
    df = build_pilot_fact_dataframe(cells, sources, vn30)
    if not args.no_reference:
        args.reference.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(args.reference, index=False, encoding="utf-8")
    exported = export_snapshot(df, args.output_dir, snapshot_tag="pilot_tv4_v0.1")
    print(
        f"TV4 evidence snapshot: {len(df)} facts for {', '.join(sorted(df['ticker'].unique()))}; "
        f"reference={args.reference if not args.no_reference else '(skipped)'}; "
        f"snapshot={exported['csv']}"
    )


if __name__ == "__main__":
    main()
