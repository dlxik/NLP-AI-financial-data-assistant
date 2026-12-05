"""Phase 2 VN30 ETL pipeline: normalize VCI statements into Snapshot v1.0.

Builds the eligible VN30 (26 KEEP tickers, 2020Q1..2026Q3 + FY2020..FY2025)
standardized datasets:
1. Long format ``fact_financials`` (compatible with ``FactStore`` via ``semantic_adapter``)
2. Wide format ``fact_financials_wide`` (for LLM Method A on normalized columns)
3. Raw CSV ``raw_statements`` (unnormalized VCI fields for auxiliary experiment B1)
4. SHA-256 manifest, coverage audit, and stratified counts for TV5 QA.
"""

from __future__ import annotations

import argparse
import calendar
from dataclasses import dataclass
from datetime import date, datetime, timezone
import json
from pathlib import Path
import time
from typing import Any, Iterable

import pandas as pd
import requests

from .pilot_etl import (
    DEFAULT_VN30_PATH,
    _quarter_date_bounds,
    _sha256_file,
    derive_single_quarter_from_ytd,
    load_vn30_reference,
)
from .schema import (
    CANONICAL_ITEM_CATALOG,
    FACT_FINANCIALS_COLUMNS,
    FactFinancialRecord,
    build_fact_id,
    records_to_dataframe,
    validate_fact_dataframe,
)

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CACHE_DIR = ROOT / "data/raw/vci_cache"
DEFAULT_SNAPSHOT_DIR = ROOT / "data/snapshots/v1.0"
DEFAULT_PUBLIC_MANIFEST = ROOT / "data/reference/snapshot_v1.0_manifest.json"
DEFAULT_RAW_METRICS_META = DEFAULT_CACHE_DIR / "_metrics_meta.json"

VCI_BASE_URL = "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company"
VCI_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://iq.vietcap.com.vn",
    "Referer": "https://iq.vietcap.com.vn/",
    "Accept": "application/json",
}

VCI_SECTIONS: dict[str, str] = {
    "IS": "INCOME_STATEMENT",
    "BS": "BALANCE_SHEET",
    "CF": "CASH_FLOW",
}

# Canonical wide-format metric columns (in VND; bank `net_revenue` remains NaN).
WIDE_VALUE_COLUMNS: tuple[str, ...] = (
    "net_revenue",
    "gross_profit",
    "bank_interest_income",
    "net_interest_income",
    "total_operating_income",
    "net_income_total",
    "net_income_parent",
    "total_assets",
    "total_liabilities",
    "equity_total",
    "nci",
    "equity_parent",
    "operating_cash_flow",
    "investing_cash_flow",
    "financing_cash_flow",
)

WIDE_ID_COLUMNS: tuple[str, ...] = (
    "ticker",
    "entity_group",
    "fiscal_year",
    "fiscal_quarter",
    "period_type",
    "period_label",
    "period_start",
    "period_end",
    "consolidation_scope",
    "as_of_date",
    "report_version",
    "is_restated",
)

REPORT_VERSION_PRIORITY: dict[str, int] = {
    "original": 1,
    "reviewed": 2,
    "audited": 3,
    "restated": 4,
}


@dataclass(frozen=True)
class VciFieldSpec:
    """Mapping from a VCI financial-statement field to canonical `fact_financials` item."""

    item_code: str
    statement_type: str
    item_type: str
    vci_field: str | None = None
    derived_formula: str | None = None
    derived_inputs: tuple[str, ...] = ()


NON_FINANCIAL_SPECS: tuple[VciFieldSpec, ...] = (
    VciFieldSpec("net_revenue", "IS", "flow", "isa3"),
    VciFieldSpec("gross_profit", "IS", "flow", "isa5"),
    VciFieldSpec("net_income_total", "IS", "flow", "isa20"),
    VciFieldSpec("net_income_parent", "IS", "flow", "isa22"),
    VciFieldSpec("total_assets", "BS", "stock", "bsa53"),
    VciFieldSpec("total_liabilities", "BS", "stock", "bsa54"),
    VciFieldSpec("equity_total", "BS", "stock", "bsa78"),
    VciFieldSpec("nci", "BS", "stock", "bsa210"),
    VciFieldSpec(
        "equity_parent",
        "BS",
        "stock",
        derived_formula="equity_total - nci",
        derived_inputs=("equity_total", "nci"),
    ),
    VciFieldSpec("operating_cash_flow", "CF", "flow", "cfa18"),
    VciFieldSpec("investing_cash_flow", "CF", "flow", "cfa26"),
    VciFieldSpec("financing_cash_flow", "CF", "flow", "cfa34"),
)

BANK_SPECS: tuple[VciFieldSpec, ...] = (
    VciFieldSpec("bank_interest_income", "IS", "flow", "isb25"),
    VciFieldSpec("net_interest_income", "IS", "flow", "isb27"),
    VciFieldSpec("total_operating_income", "IS", "flow", "isb38"),
    VciFieldSpec("net_income_total", "IS", "flow", "isa20"),
    VciFieldSpec("net_income_parent", "IS", "flow", "isa22"),
    VciFieldSpec("total_assets", "BS", "stock", "bsa53"),
    VciFieldSpec("equity_total", "BS", "stock", "bsa78"),
    VciFieldSpec("nci", "BS", "stock", "bsa210"),
    VciFieldSpec(
        "equity_parent",
        "BS",
        "stock",
        derived_formula="equity_total - nci",
        derived_inputs=("equity_total", "nci"),
    ),
    VciFieldSpec("operating_cash_flow", "CF", "flow", "cfa18"),
    VciFieldSpec("investing_cash_flow", "CF", "flow", "cfa26"),
    VciFieldSpec("financing_cash_flow", "CF", "flow", "cfa34"),
)


def get_eligible_vn30_tickers(vn30_df: pd.DataFrame) -> list[tuple[str, str]]:
    """Return sorted `(ticker, entity_group)` pairs for `keep_status == KEEP`."""
    kept = vn30_df.loc[vn30_df["keep_status"] == "KEEP", ["ticker", "entity_group"]]
    return sorted((str(r.ticker).upper().strip(), str(r.entity_group).strip()) for r in kept.itertuples())


def _period_end_date(year: int, quarter: int) -> date:
    if quarter == 0:
        return date(year, 12, 31)
    end_month = quarter * 3
    return date(year, end_month, calendar.monthrange(year, end_month)[1])


def infer_vci_version(
    *,
    period_type: str,
    fiscal_year: int,
    fiscal_quarter: int,
    public_date: date,
) -> tuple[str, bool]:
    """Infer `(report_version, is_restated)` from filing lag and period type."""
    if period_type == "FY":
        return "audited", False

    lag_days = (public_date - _period_end_date(fiscal_year, fiscal_quarter)).days
    if lag_days > 120:
        return "restated", True
    if fiscal_quarter == 4 and lag_days >= 55:
        return "audited", False
    if fiscal_quarter == 2 and lag_days >= 40:
        return "reviewed", False
    return "original", False


def _parse_iso_date(raw: Any) -> date | None:
    if not raw:
        return None
    text = str(raw).strip()[:10]
    if len(text) != 10:
        return None
    return date.fromisoformat(text)


def _fallback_as_of_date(fiscal_year: int, fiscal_quarter: int, period_type: str) -> date:
    """Conservative statutory deadline fallback if a source row lacks `publicDate`."""
    end_d = _period_end_date(fiscal_year, fiscal_quarter)
    lag = 90 if period_type == "FY" else (60 if fiscal_quarter == 2 else 30)
    return date.fromordinal(end_d.toordinal() + lag)


def fetch_vci_section(
    ticker: str,
    section: str,
    *,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    refresh: bool = False,
    delay_sec: float = 0.5,
) -> dict[str, Any]:
    """Fetch a single VCI statement section (`IS`, `BS`, `CF`) with disk cache and backoff."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"{ticker.upper()}_{section}.json"
    if not refresh and cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("data"):
            return cached["data"]

    api_section = VCI_SECTIONS[section]
    url = f"{VCI_BASE_URL}/{ticker.upper()}/financial-statement?section={api_section}"
    last_err: Exception | None = None
    for attempt in range(5):
        time.sleep(delay_sec * (attempt + 1))
        try:
            resp = requests.get(url, headers=VCI_HEADERS, timeout=25)
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("successful") and payload.get("data"):
                cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
                return payload["data"]
            last_err = RuntimeError(f"VCI returned unsuccessful payload: {payload.get('msg')}")
        except Exception as exc:  # noqa: BLE001
            last_err = exc
    raise RuntimeError(f"Failed to fetch VCI {ticker} {section}: {last_err}")


def fetch_vci_metrics_metadata(
    sample_tickers: Iterable[str] = ("FPT", "VCB"),
    *,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    refresh: bool = False,
) -> dict[str, dict[str, str]]:
    """Fetch field->Vietnamese label metadata for raw B1 exports."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    meta_path = cache_dir / "_metrics_meta.json"
    if not refresh and meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))

    labels: dict[str, dict[str, str]] = {}
    for ticker in sample_tickers:
        url = f"{VCI_BASE_URL}/{ticker.upper()}/financial-statement/metrics"
        resp = requests.get(url, headers=VCI_HEADERS, timeout=25)
        resp.raise_for_status()
        data = resp.json().get("data") or {}
        for sec_key, sec_code in (("INCOME_STATEMENT", "IS"), ("BALANCE_SHEET", "BS"), ("CASH_FLOW", "CF")):
            sec_map = labels.setdefault(sec_code, {})
            for entry in data.get(sec_key, []):
                fld = entry.get("field")
                title = entry.get("titleVi")
                if fld and title and fld not in sec_map:
                    sec_map[str(fld)] = str(title)
    meta_path.write_text(json.dumps(labels, ensure_ascii=False, indent=2), encoding="utf-8")
    return labels


def load_all_vci_cached(
    tickers: Iterable[tuple[str, str]],
    *,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    refresh: bool = False,
    fetch_missing: bool = True,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Load `IS`, `BS`, `CF` VCI payloads for all tickers from cache (fetching if allowed)."""
    bundle: dict[str, dict[str, dict[str, Any]]] = {}
    for ticker, _group in tickers:
        sec_map: dict[str, dict[str, Any]] = {}
        for sec in ("IS", "BS", "CF"):
            cache_path = cache_dir / f"{ticker.upper()}_{sec}.json"
            if not fetch_missing and not cache_path.exists():
                raise FileNotFoundError(f"Missing cached VCI file: {cache_path}")
            sec_map[sec] = fetch_vci_section(ticker, sec, cache_dir=cache_dir, refresh=refresh)
        bundle[ticker.upper()] = sec_map
    return bundle


def normalize_ticker_vci_records(
    ticker: str,
    entity_group: str,
    vci_sections: dict[str, dict[str, Any]],
    *,
    min_year: int = 2020,
    max_period: tuple[int, int] = (2026, 3),
    max_fy_year: int = 2025,
    ingested_at: str | None = None,
) -> list[FactFinancialRecord]:
    """Convert one ticker's VCI `IS`, `BS`, `CF` payloads into `FactFinancialRecord`s."""
    specs = NON_FINANCIAL_SPECS if entity_group == "non_financial" else BANK_SPECS
    direct_specs = [s for s in specs if s.vci_field is not None]
    derived_specs = [s for s in specs if s.derived_formula is not None]

    # Index quarterly and annual payloads by (section, year, quarter)
    q_index: dict[tuple[str, int, int], dict[str, Any]] = {}
    y_index: dict[tuple[str, int], dict[str, Any]] = {}
    for sec, payload in vci_sections.items():
        for rec in payload.get("quarters") or []:
            yr = int(rec["yearReport"])
            qt = int(rec["lengthReport"])
            if qt in (1, 2, 3, 4) and yr >= min_year and (yr, qt) <= max_period:
                q_index[(sec, yr, qt)] = rec
        for rec in payload.get("years") or []:
            yr = int(rec["yearReport"])
            if min_year <= yr <= max_fy_year:
                y_index[(sec, yr)] = rec

    ts = ingested_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records: list[FactFinancialRecord] = []

    def emit_period_records(
        *,
        period_type: str,
        fiscal_year: int,
        fiscal_quarter: int,
        period_start: str,
        period_end: str,
        lookup_sec_fn: Any,
        include_bs: bool,
    ) -> None:
        direct_by_item: dict[str, FactFinancialRecord] = {}
        period_tag = f"FY{fiscal_year}" if period_type == "FY" else f"{fiscal_year}Q{fiscal_quarter}"

        for spec in direct_specs:
            if not include_bs and spec.statement_type == "BS":
                continue
            raw_rec = lookup_sec_fn(spec.statement_type)
            if not raw_rec:
                continue
            raw_val = raw_rec.get(spec.vci_field)
            if raw_val is None:
                continue
            pub_d = _parse_iso_date(raw_rec.get("publicDate")) or _fallback_as_of_date(
                fiscal_year, fiscal_quarter, period_type
            )
            rep_ver, is_restated = infer_vci_version(
                period_type=period_type,
                fiscal_year=fiscal_year,
                fiscal_quarter=fiscal_quarter,
                public_date=pub_d,
            )
            cat_spec = CANONICAL_ITEM_CATALOG[(entity_group, spec.item_code)]
            rec = FactFinancialRecord(
                ticker=ticker.upper(),
                entity_group=entity_group,
                statement_type=spec.statement_type,
                item_code=spec.item_code,
                item_name_vi=cat_spec.item_name_vi,
                item_type=spec.item_type,
                fiscal_year=fiscal_year,
                fiscal_quarter=fiscal_quarter,
                period_type=period_type,
                period_start=period_start,
                period_end=period_end,
                value=float(raw_val),
                unit="VND",
                consolidation_scope="consolidated",
                as_of_date=pub_d.isoformat(),
                report_version=rep_ver,
                is_restated=is_restated,
                source_report_id=f"{ticker.upper()}_{period_tag}_CONSOL_{rep_ver.upper()}",
                source_ref=f"vci:{ticker.upper()}:{period_tag}:{spec.statement_type}:{spec.vci_field}",
                derived_from="",
                ingested_at=ts,
            ).finalize()
            records.append(rec)
            direct_by_item[spec.item_code] = rec

        for spec in derived_specs:
            if not include_bs and spec.statement_type == "BS":
                continue
            if not all(inp in direct_by_item for inp in spec.derived_inputs):
                continue
            in_recs = [direct_by_item[inp] for inp in spec.derived_inputs]
            # Currently all derived catalog items are `a - b` (`equity_parent = equity_total - nci`).
            val = float(in_recs[0].value) - float(in_recs[1].value)
            as_of = max(r.as_of_date for r in in_recs)
            rep_ver = max(in_recs, key=lambda r: REPORT_VERSION_PRIORITY[r.report_version]).report_version
            is_restated = any(r.is_restated for r in in_recs)
            cat_spec = CANONICAL_ITEM_CATALOG[(entity_group, spec.item_code)]
            lineage = json.dumps(
                {
                    "formula": spec.derived_formula,
                    "inputs": [r.fact_id for r in in_recs],
                    "source": "vci",
                },
                ensure_ascii=False,
            )
            rec = FactFinancialRecord(
                ticker=ticker.upper(),
                entity_group=entity_group,
                statement_type=spec.statement_type,
                item_code=spec.item_code,
                item_name_vi=cat_spec.item_name_vi,
                item_type=spec.item_type,
                fiscal_year=fiscal_year,
                fiscal_quarter=fiscal_quarter,
                period_type=period_type,
                period_start=period_start,
                period_end=period_end,
                value=val,
                unit="VND",
                consolidation_scope="consolidated",
                as_of_date=as_of,
                report_version=rep_ver,
                is_restated=is_restated,
                source_report_id=f"{ticker.upper()}_{period_tag}_CONSOL_{rep_ver.upper()}",
                source_ref=f"derived:{spec.derived_formula}",
                derived_from=lineage,
                ingested_at=ts,
            ).finalize()
            records.append(rec)

    # 1. Single quarters (`Q`) across IS, BS, CF
    quarter_keys = sorted({(yr, qt) for (_sec, yr, qt) in q_index})
    for yr, qt in quarter_keys:
        p_start, p_end = _quarter_date_bounds(yr, qt)
        emit_period_records(
            period_type="Q",
            fiscal_year=yr,
            fiscal_quarter=qt,
            period_start=p_start,
            period_end=p_end,
            lookup_sec_fn=lambda sec, y=yr, q=qt: q_index.get((sec, y, q)),
            include_bs=True,
        )

    # 2. Full-year audited flows (`FY`, `fiscal_quarter=0`) across IS and CF
    year_keys = sorted({yr for (_sec, yr) in y_index})
    for yr in year_keys:
        emit_period_records(
            period_type="FY",
            fiscal_year=yr,
            fiscal_quarter=0,
            period_start=f"{yr}-01-01",
            period_end=f"{yr}-12-31",
            lookup_sec_fn=lambda sec, y=yr: y_index.get((sec, y)),
            include_bs=False,
        )

    return records


def build_vn30_long_dataframe(
    vn30_df: pd.DataFrame,
    vci_bundle: dict[str, dict[str, dict[str, Any]]],
    *,
    min_year: int = 2020,
    max_period: tuple[int, int] = (2026, 3),
    max_fy_year: int = 2025,
    ingested_at: str | None = None,
) -> pd.DataFrame:
    """Build and validate `fact_financials` (long format) for all eligible VN30 tickers."""
    eligible = get_eligible_vn30_tickers(vn30_df)
    ts = ingested_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    all_records: list[FactFinancialRecord] = []
    for ticker, group in eligible:
        if ticker not in vci_bundle:
            raise KeyError(f"Missing VCI bundle for eligible VN30 ticker {ticker}")
        all_records.extend(
            normalize_ticker_vci_records(
                ticker,
                group,
                vci_bundle[ticker],
                min_year=min_year,
                max_period=max_period,
                max_fy_year=max_fy_year,
                ingested_at=ts,
            )
        )

    df = records_to_dataframe(all_records)
    # Apply YTD -> Q flow derivation guard if any ticker-year lacks direct Q rows.
    df = derive_single_quarter_from_ytd(df)
    errors = validate_fact_dataframe(df)
    if errors:
        raise ValueError(f"VN30 fact_financials failed validation: {errors}")

    df = df.sort_values(
        ["ticker", "fiscal_year", "fiscal_quarter", "period_type", "statement_type", "item_code", "as_of_date"]
    ).reset_index(drop=True)
    return df.loc[:, list(FACT_FINANCIALS_COLUMNS)]


def _format_period_label(fiscal_year: int, fiscal_quarter: int, period_type: str) -> str:
    if period_type == "FY":
        return f"FY{fiscal_year}"
    if period_type == "YTD":
        return f"{fiscal_quarter * 3}M{fiscal_year}"
    return f"{fiscal_year}Q{fiscal_quarter}"


def build_wide_dataframe(long_df: pd.DataFrame) -> pd.DataFrame:
    """Pivot validated `fact_financials` into wide format for Method A (LLM + Pandas).

    Preserves `as_of_date`, `report_version`, and `is_restated` per period row so
    Method A can enforce point-in-time filtering (`as_of_date <= question_date`).
    For `bank` rows, `net_revenue` and non-bank items remain `NaN`.
    """
    errors = validate_fact_dataframe(long_df)
    if errors:
        raise ValueError(f"Cannot build wide table from invalid long DataFrame: {errors}")

    cols = list(WIDE_ID_COLUMNS) + list(WIDE_VALUE_COLUMNS)
    if long_df.empty:
        return pd.DataFrame(columns=cols)

    df = long_df.copy()
    df["period_label"] = [
        _format_period_label(int(y), int(q), str(pt))
        for y, q, pt in zip(df["fiscal_year"], df["fiscal_quarter"], df["period_type"])
    ]
    df["_ver_prio"] = df["report_version"].map(lambda v: REPORT_VERSION_PRIORITY.get(str(v), 0))

    group_cols = [
        "ticker",
        "entity_group",
        "fiscal_year",
        "fiscal_quarter",
        "period_type",
        "period_label",
        "period_start",
        "period_end",
        "consolidation_scope",
    ]
    rows: list[dict[str, Any]] = []
    for key_vals, grp in df.groupby(group_cols, sort=False):
        meta = dict(zip(group_cols, key_vals))
        # Aggregate per period; if sections share a period with different `as_of_date`
        # (e.g. IS/BS vs CF), use the conservative max `as_of_date` so no row exposes
        # unreleased figures before all fields in that row were published.
        best_idx = grp.sort_values(["as_of_date", "_ver_prio"]).groupby("item_code", as_index=False).tail(1)
        meta["as_of_date"] = str(best_idx["as_of_date"].max())
        meta["report_version"] = str(
            best_idx.loc[best_idx["_ver_prio"].idxmax(), "report_version"]
        )
        meta["is_restated"] = bool(best_idx["is_restated"].astype(bool).any())
        item_vals = dict(zip(best_idx["item_code"], best_idx["value"]))
        for col in WIDE_VALUE_COLUMNS:
            meta[col] = item_vals.get(col)
        rows.append(meta)

    wide = pd.DataFrame(rows, columns=cols)
    wide = wide.sort_values(["ticker", "fiscal_year", "fiscal_quarter", "period_type"]).reset_index(drop=True)
    return wide


def build_raw_vci_dataframe(
    tickers: Iterable[tuple[str, str]],
    vci_bundle: dict[str, dict[str, dict[str, Any]]],
    metrics_meta: dict[str, dict[str, str]] | None = None,
    *,
    min_year: int = 2020,
    max_period: tuple[int, int] = (2026, 3),
    max_fy_year: int = 2025,
) -> pd.DataFrame:
    """Export unnormalized raw VCI fields to CSV for auxiliary experiment B1."""
    meta = metrics_meta or {}
    rows: list[dict[str, Any]] = []
    for ticker, group in tickers:
        specs = NON_FINANCIAL_SPECS if group == "non_financial" else BANK_SPECS
        sec_fields: dict[str, list[str]] = {}
        for s in specs:
            if s.vci_field:
                sec_fields.setdefault(s.statement_type, []).append(s.vci_field)

        sec_map = vci_bundle[ticker.upper()]
        for sec, fields in sec_fields.items():
            payload = sec_map[sec]
            for period_kind, items_list in (("Q", payload.get("quarters") or []), ("FY", payload.get("years") or [])):
                for rec in items_list:
                    yr = int(rec["yearReport"])
                    lr = int(rec["lengthReport"])
                    if period_kind == "Q":
                        if yr < min_year or (yr, lr) > max_period or lr not in (1, 2, 3, 4):
                            continue
                    else:
                        if yr < min_year or yr > max_fy_year:
                            continue
                    for fld in fields:
                        val = rec.get(fld)
                        if val is None:
                            continue
                        rows.append(
                            {
                                "ticker": ticker.upper(),
                                "entity_group": group,
                                "section": sec,
                                "fiscal_year": yr,
                                "length_report": lr,
                                "period_kind": period_kind,
                                "public_date": str(rec.get("publicDate") or "")[:10],
                                "create_date": str(rec.get("createDate") or "")[:19],
                                "update_date": str(rec.get("updateDate") or "")[:19],
                                "raw_field": fld,
                                "raw_label_vi": meta.get(sec, {}).get(fld, ""),
                                "raw_value": float(val),
                            }
                        )
    return pd.DataFrame(rows).sort_values(
        ["ticker", "section", "fiscal_year", "length_report", "raw_field"]
    ).reset_index(drop=True)


def audit_vn30_snapshot(long_df: pd.DataFrame, wide_df: pd.DataFrame, vn30_df: pd.DataFrame) -> dict[str, Any]:
    """Run accounting, coverage, and TV5 stratification audits on Snapshot v1.0."""
    eligible = get_eligible_vn30_tickers(vn30_df)
    expected_q = [(y, q) for y in range(2020, 2027) for q in range(1, 5) if (y, q) <= (2026, 3)]
    expected_fy = list(range(2020, 2026))

    coverage: dict[str, Any] = {}
    for ticker, group in eligible:
        sub = long_df[long_df["ticker"] == ticker]
        q_present = {(int(r.fiscal_year), int(r.fiscal_quarter)) for r in sub[sub["period_type"] == "Q"].itertuples()}
        fy_present = {int(r.fiscal_year) for r in sub[sub["period_type"] == "FY"].itertuples()}
        missing_q = [f"{y}Q{q}" for y, q in expected_q if (y, q) not in q_present]
        missing_fy = [y for y in expected_fy if y not in fy_present]
        coverage[ticker] = {
            "entity_group": group,
            "rows": int(len(sub)),
            "quarters_present": len(q_present),
            "quarters_expected": len(expected_q),
            "missing_quarters": missing_q,
            "fy_present": len(fy_present),
            "fy_expected": len(expected_fy),
            "missing_fy": missing_fy,
        }

    # Balance sheet identity check for non-financial wide rows
    nf_wide = wide_df[(wide_df["entity_group"] == "non_financial") & (wide_df["period_type"] == "Q")]
    bs_imbalance_count = 0
    max_bs_diff_vnd = 0.0
    for r in nf_wide.itertuples():
        if pd.notna(r.total_assets) and pd.notna(r.total_liabilities) and pd.notna(r.equity_total):
            diff = abs(float(r.total_assets) - (float(r.total_liabilities) + float(r.equity_total)))
            max_bs_diff_vnd = max(max_bs_diff_vnd, diff)
            if diff > 1.0:
                bs_imbalance_count += 1

    # Sum(Q1..Q4) vs audited FY reconciliation report (audit adjustments indicator)
    flow_q = long_df[(long_df["item_type"] == "flow") & (long_df["period_type"] == "Q")]
    flow_fy = long_df[(long_df["item_type"] == "flow") & (long_df["period_type"] == "FY")]
    q_sums = (
        flow_q.groupby(["ticker", "item_code", "fiscal_year"], as_index=False)["value"]
        .agg(["sum", "count"])
        .reset_index()
    )
    merged = flow_fy.merge(q_sums, on=["ticker", "item_code", "fiscal_year"], how="inner")
    merged = merged[merged["count"] == 4]
    reconcile_diffs = merged[(merged["value"] - merged["sum"]).abs() > 10.0]

    # Bank net_revenue invariant
    bank_wide_net_rev = int(wide_df.loc[wide_df["entity_group"] == "bank", "net_revenue"].notna().sum())

    # TV5 100-sample stratification population breakdown
    is_derived = long_df["derived_from"].fillna("").astype(str).str.len() > 0
    stratification = {
        "by_entity_group": {k: int(v) for k, v in long_df["entity_group"].value_counts().to_dict().items()},
        "by_statement_type": {k: int(v) for k, v in long_df["statement_type"].value_counts().to_dict().items()},
        "by_period_type": {k: int(v) for k, v in long_df["period_type"].value_counts().to_dict().items()},
        "by_report_version": {k: int(v) for k, v in long_df["report_version"].value_counts().to_dict().items()},
        "by_value_origin": {
            "direct": int((~is_derived).sum()),
            "derived": int(is_derived.sum()),
        },
    }

    return {
        "ticker_count": len(eligible),
        "all_tickers_complete_2020_2026Q3": all(
            not info["missing_quarters"] and not info["missing_fy"] for info in coverage.values()
        ),
        "coverage": coverage,
        "quality_checks": {
            "non_financial_bs_rows_checked": int(len(nf_wide)),
            "non_financial_bs_imbalance_gt_1vnd": bs_imbalance_count,
            "non_financial_bs_max_diff_vnd": max_bs_diff_vnd,
            "bank_wide_non_null_net_revenue": bank_wide_net_rev,
            "flow_fy_vs_sum_4q_checked": int(len(merged)),
            "flow_fy_vs_sum_4q_audit_adjustment_cases": int(len(reconcile_diffs)),
        },
        "stratification_population": stratification,
    }


def export_vn30_snapshot(
    long_df: pd.DataFrame,
    wide_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    vn30_df: pd.DataFrame,
    *,
    output_dir: Path = DEFAULT_SNAPSHOT_DIR,
    public_manifest_path: Path | None = DEFAULT_PUBLIC_MANIFEST,
    snapshot_version: str = "v1.0",
) -> dict[str, Any]:
    """Export Snapshot v1.0 files (`long`, `wide`, `raw`) + SHA-256 manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)

    long_csv = output_dir / f"fact_financials_vn30_{snapshot_version}.csv"
    long_parquet = output_dir / f"fact_financials_vn30_{snapshot_version}.parquet"
    wide_csv = output_dir / f"fact_financials_wide_{snapshot_version}.csv"
    wide_parquet = output_dir / f"fact_financials_wide_{snapshot_version}.parquet"
    raw_csv = output_dir / f"raw_statements_{snapshot_version}.csv"

    long_df.to_csv(long_csv, index=False, encoding="utf-8")
    long_df.to_parquet(long_parquet, index=False, engine="pyarrow")
    wide_df.to_csv(wide_csv, index=False, encoding="utf-8")
    wide_df.to_parquet(wide_parquet, index=False, engine="pyarrow")
    raw_df.to_csv(raw_csv, index=False, encoding="utf-8")

    audit = audit_vn30_snapshot(long_df, wide_df, vn30_df)
    data_files = []
    for path, fmt, row_count, cols in (
        (long_csv, "long_csv", len(long_df), list(long_df.columns)),
        (long_parquet, "long_parquet", len(long_df), list(long_df.columns)),
        (wide_csv, "wide_csv", len(wide_df), list(wide_df.columns)),
        (wide_parquet, "wide_parquet", len(wide_df), list(wide_df.columns)),
        (raw_csv, "raw_csv", len(raw_df), list(raw_df.columns)),
    ):
        data_files.append(
            {
                "path": path.name,
                "format": fmt,
                "sha256": _sha256_file(path),
                "bytes": path.stat().st_size,
                "rows": int(row_count),
                "columns": cols,
            }
        )

    manifest = {
        "snapshot_version": snapshot_version,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "Vietcap IQ (iq.vietcap.com.vn) consolidated financial statements",
        "licensing": {
            "public_repo_allowed": False,
            "reason": (
                "Third-party financial database rows must stay local/internal per kehoach.md "
                "section 5.1 and docs/data/tv1_data_licensing_review.md section 3.2; commit only manifest/hashes."
            ),
        },
        "scope": {
            "vn30_freeze_date": "2026-11-27",
            "eligible_tickers": [t for t, _ in get_eligible_vn30_tickers(vn30_df)],
            "excluded_tickers": sorted(
                vn30_df.loc[vn30_df["keep_status"] == "EXCLUDE", "ticker"].astype(str).tolist()
            ),
            "quarters": "2020Q1..2026Q3",
            "fy_years": "2020..2025",
            "unit": "VND",
        },
        "data_files": data_files,
        "audit": audit,
        "caveats": [
            "All values are from Vietcap IQ consolidated statements in VND with reported `publicDate` as `as_of_date`.",
            "In Vietcap IQ, some tickers keep original filing dates for Q4 while others update Q4 values and `publicDate` to the audited FY release date; pre-audit Q4 revisions are not reconstructed unless explicitly sourced.",
            "When `sum(Q1..Q4)` differs from `FY` (`flow_fy_vs_sum_4q_audit_adjustment_cases`), Semantic Layer prefers `FY` (`YTD Q4`) for annual/TTM@Q4 queries per rule T6 while preserving reported quarterly rows.",
            "TV5 stratified 100-value audit against original issuer PDFs is tracked separately in Giai doan 2 phase gate.",
        ],
    }

    manifest_path = output_dir / f"manifest_{snapshot_version}.json"
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    manifest_path.write_text(manifest_text, encoding="utf-8")
    if public_manifest_path is not None:
        public_manifest_path.parent.mkdir(parents=True, exist_ok=True)
        public_manifest_path.write_text(manifest_text, encoding="utf-8")

    return {
        "manifest_path": str(manifest_path),
        "public_manifest_path": str(public_manifest_path) if public_manifest_path else None,
        "manifest": manifest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build VN30 Phase 2 Snapshot v1.0")
    parser.add_argument("--vn30-csv", type=Path, default=DEFAULT_VN30_PATH)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_SNAPSHOT_DIR)
    parser.add_argument("--public-manifest", type=Path, default=DEFAULT_PUBLIC_MANIFEST)
    parser.add_argument("--refresh", action="store_true", help="Re-fetch raw JSON from VCI API")
    parser.add_argument("--offline", action="store_true", help="Fail if any raw cache JSON is missing")
    parser.add_argument("--ingested-at", type=str, default=None, help="Optional fixed ISO timestamp")
    args = parser.parse_args(argv)

    vn30_df = load_vn30_reference(args.vn30_csv)
    eligible = get_eligible_vn30_tickers(vn30_df)
    vci_bundle = load_all_vci_cached(
        eligible,
        cache_dir=args.cache_dir,
        refresh=args.refresh,
        fetch_missing=not args.offline,
    )
    meta = fetch_vci_metrics_metadata(
        cache_dir=args.cache_dir,
        refresh=args.refresh,
    )
    long_df = build_vn30_long_dataframe(vn30_df, vci_bundle, ingested_at=args.ingested_at)
    wide_df = build_wide_dataframe(long_df)
    raw_df = build_raw_vci_dataframe(eligible, vci_bundle, metrics_meta=meta)
    exported = export_vn30_snapshot(
        long_df,
        wide_df,
        raw_df,
        vn30_df,
        output_dir=args.output_dir,
        public_manifest_path=args.public_manifest,
    )
    m = exported["manifest"]
    print(
        f"Snapshot {m['snapshot_version']} built: "
        f"{len(long_df)} long rows, {len(wide_df)} wide rows, {len(raw_df)} raw rows; "
        f"manifest={exported['manifest_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
