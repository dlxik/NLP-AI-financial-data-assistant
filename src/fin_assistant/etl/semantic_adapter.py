"""Adapter aligning TV1 (`fact_financials`) outputs with TV2 (`FactStore`) input contract."""

from __future__ import annotations

from typing import Iterable

import pandas as pd

from fin_assistant.etl.schema import validate_fact_dataframe
from fin_assistant.semantic.store import FACT_COLUMNS, OPTIONAL_FACT_COLUMNS, FactStore

TV1_TO_TV2_ITEM_CODE: dict[str, str] = {
    "net_revenue": "IS.NET_REVENUE",
    "gross_profit": "IS.GROSS_PROFIT",
    "net_income_total": "IS.NPAT",
    "net_income_parent": "IS.NPAT_PARENT",
    "total_assets": "BS.TOTAL_ASSETS",
    "total_liabilities": "BS.TOTAL_LIABILITIES",
    "equity_total": "BS.EQUITY_TOTAL",
    "nci": "BS.NCI",
    "equity_parent": "BS.EQUITY_PARENT",
    "bank_interest_income": "IS.BANK_INTEREST_INCOME",
    "net_interest_income": "IS.BANK_NII",
    "total_operating_income": "IS.BANK_TOI",
    "operating_cash_flow": "CF.OPERATING_CASH_FLOW",
    "investing_cash_flow": "CF.INVESTING_CASH_FLOW",
    "financing_cash_flow": "CF.FINANCING_CASH_FLOW",
}

REPORT_VERSION_TO_INT: dict[str, int] = {
    "original": 1,
    "reviewed": 2,
    "audited": 3,
    "restated": 4,
}

SCOPE_TO_TV2: dict[str, str] = {
    "consolidated": "consolidated",
    "parent": "separate",
    "separate": "separate",
}


def _map_report_version(value: object) -> int:
    if isinstance(value, (int, float)) and not pd.isna(value):
        return int(value)
    key = str(value).strip().lower()
    if key in REPORT_VERSION_TO_INT:
        return REPORT_VERSION_TO_INT[key]
    if key.isdigit():
        return int(key)
    raise ValueError(f"Unsupported report_version for FactStore adapter: {value!r}")


def to_fact_store_facts(df: pd.DataFrame) -> pd.DataFrame:
    """Convert a validated TV1 `fact_financials` DataFrame to TV2 `FactStore` schema."""
    errors = validate_fact_dataframe(df)
    if errors:
        raise ValueError(f"TV1 fact_financials failed validation: {errors}")

    target_cols = list(FACT_COLUMNS) + list(OPTIONAL_FACT_COLUMNS)
    if df.empty:
        return pd.DataFrame(columns=target_cols)

    out = df.copy()
    out["ticker"] = out["ticker"].astype(str).str.upper().str.strip()
    out["item_code"] = out["item_code"].map(lambda c: TV1_TO_TV2_ITEM_CODE.get(str(c), str(c)))
    out["scope"] = out["consolidation_scope"].map(
        lambda s: SCOPE_TO_TV2.get(str(s).strip().lower(), str(s).strip().lower())
    )
    out["report_version"] = out["report_version"].map(_map_report_version)

    # FactStore restricts period_type to {"Q", "YTD"} with fiscal_quarter in 1..4.
    # Full-year (FY) cumulative flows map to Q4 YTD, while stock FY maps to Q4 end-of-quarter.
    is_fy = out["period_type"] == "FY"
    if is_fy.any():
        out.loc[is_fy, "fiscal_quarter"] = 4
        is_stock_fy = is_fy & (out["item_type"] == "stock")
        out.loc[is_fy & (~is_stock_fy), "period_type"] = "YTD"
        out.loc[is_stock_fy, "period_type"] = "Q"

    # Drop any exact composite-key duplicates caused by FY->Q4 normalization,
    # keeping the latest as_of_date / non-empty derived_from entry.
    key_cols = ["ticker", "fiscal_year", "fiscal_quarter", "period_type", "item_code", "scope", "report_version", "as_of_date"]
    out = out.sort_values(["as_of_date", "report_version"], ascending=[True, True])
    out = out.drop_duplicates(subset=key_cols, keep="last").reset_index(drop=True)

    out["is_restated"] = out["is_restated"].astype(bool)
    out["derived_from"] = out["derived_from"].fillna("").astype(str)

    return out.loc[:, target_cols]


def to_fact_store_companies(
    vn30_df: pd.DataFrame,
    *,
    keep_only: bool = True,
    tickers: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Convert TV1 VN30 reference DataFrame into TV2 `companies` DataFrame."""
    df = vn30_df.copy()
    if keep_only and "keep_status" in df.columns:
        df = df[df["keep_status"] == "KEEP"]
    if tickers is not None:
        wanted = {t.upper().strip() for t in tickers}
        df = df[df["ticker"].astype(str).str.upper().isin(wanted)]

    group_col = "group" if "group" in df.columns else "entity_group"
    rows = []
    for rec in df.to_dict("records"):
        row = {
            "ticker": str(rec["ticker"]).upper().strip(),
            "group": str(rec[group_col]).strip(),
            "scope": SCOPE_TO_TV2.get(str(rec.get("scope", "consolidated")).lower(), "consolidated"),
        }
        if rec.get("company_name"):
            row["name"] = str(rec["company_name"])
        rows.append(row)

    if not rows:
        return pd.DataFrame(columns=["ticker", "group", "scope", "name"])
    return pd.DataFrame(rows).drop_duplicates(subset=["ticker"], keep="first").reset_index(drop=True)


def build_fact_store(
    facts_df: pd.DataFrame,
    vn30_df: pd.DataFrame,
    *,
    keep_only: bool = True,
    tickers: Iterable[str] | None = None,
    version_policy: str = "latest_as_of",
) -> FactStore:
    """Validate and instantiate TV2 `FactStore` directly from TV1 ETL tables."""
    companies_tv2 = to_fact_store_companies(vn30_df, keep_only=keep_only, tickers=tickers)
    facts_tv2 = to_fact_store_facts(facts_df)
    if not facts_tv2.empty and not companies_tv2.empty:
        valid_tickers = set(companies_tv2["ticker"])
        facts_tv2 = facts_tv2[facts_tv2["ticker"].isin(valid_tickers)].reset_index(drop=True)
    return FactStore(facts_tv2, companies_tv2, version_policy=version_policy)
