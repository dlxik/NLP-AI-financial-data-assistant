"""Tạo và chuẩn hóa bảng wide format cùng đặc tả văn bản cho Phương pháp A (TV3)."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from fin_assistant.etl.semantic_adapter import (
    REPORT_VERSION_TO_INT,
    SCOPE_TO_TV2,
    TV1_TO_TV2_ITEM_CODE,
    to_fact_store_companies,
    to_fact_store_facts,
)
from fin_assistant.semantic.periods import to_date
from fin_assistant.semantic.store import VERSION_POLICIES


# Ánh xạ ngược TV2 item_code -> tên cột chuẩn trong bảng wide của TV1 (vn30_etl.py).
TV2_TO_WIDE_COLUMN: dict[str, str] = {v: k for k, v in TV1_TO_TV2_ITEM_CODE.items()}
TV2_TO_WIDE_COLUMN.update(
    {
        "CF.CFO": "operating_cash_flow",
        "CF.CFI": "investing_cash_flow",
        "CF.CFF": "financing_cash_flow",
    }
)

WIDE_METRIC_COLUMNS: tuple[str, ...] = (
    "net_revenue",
    "gross_profit",
    "bank_interest_income",
    "net_interest_income",
    "total_operating_income",
    "npat",
    "npat_parent",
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

WIDE_KEY_COLUMNS: tuple[str, ...] = (
    "ticker",
    "group",
    "scope",
    "fiscal_year",
    "fiscal_quarter",
    "period_type",
    "period",
    "as_of_date",
    "report_version",
)

WIDE_SCHEMA_AND_FORMULAS_TEXT = """
MÔ TẢ BẢNG WIDE `df` (pandas.DataFrame — đơn vị tiền tệ: VND):
- Mỗi dòng ứng với một (ticker, period, period_type, scope) tại phiên bản công bố mới nhất <= question_date.
- Cột khóa & phân loại:
  * ticker (str): mã cổ phiếu VN30 (vd 'FPT', 'HPG', 'MWG', 'VCB', 'TCB').
  * group (str): 'non_financial' (phi tài chính) hoặc 'bank' (ngân hàng).
  * scope (str): 'consolidated' (hợp nhất) hoặc 'separate' (riêng).
  * fiscal_year (int), fiscal_quarter (int, 1..4).
  * period_type (str): 'Q' (chỉ tiêu flow là quý đơn lẻ; chỉ tiêu stock là số dư cuối quý)
    hoặc 'YTD' / 'FY' (lũy kế từ đầu năm tài chính hoặc cả năm cho flow).
  * period (str): 'YYYYQn' khi quý đơn lẻ (vd '2024Q4'), 'FY<YYYY>' khi cả năm ('FY2024'),
    '9M<YYYY>' khi lũy kế 9 tháng ('9M2024'), '6M<YYYY>' khi lũy kế 6 tháng.
  * as_of_date (str YYYY-MM-DD): ngày công bố báo cáo.
  * report_version (int hoặc str): phiên bản báo cáo ('original', 'reviewed', 'audited', 'restated').
  * source_refs_json (str): JSON ánh xạ tên cột -> tọa độ nguồn trên BCTC (nếu có).
- Cột chỉ tiêu tài chính (float VND hoặc NaN nếu không có):
  * Phi tài chính: net_revenue (doanh thu thuần), gross_profit (lợi nhuận gộp), total_liabilities (nợ phải trả).
  * Chung cả 2 nhóm: npat / net_income_total (LNST toàn bộ), npat_parent / net_income_parent (LNST cổ đông công ty mẹ),
    total_assets (tổng tài sản), equity_total (tổng VCSH), nci (lợi ích CĐ không kiểm soát),
    equity_parent (VCSH cổ đông mẹ = equity_total - nci), operating_cash_flow, investing_cash_flow, financing_cash_flow.
  * Ngân hàng: bank_interest_income (thu nhập lãi và tương tự), net_interest_income (NII - thu nhập lãi thuần),
    total_operating_income (TOI - tổng thu nhập hoạt động). Với bank, net_revenue luôn là NaN.

QUY TẮC TÍNH CÔNG THỨC & SỐ LIỆU KHÓ (bằng văn bản):
1. Tăng trưởng YoY: (x_t - x_{t-4}) / x_{t-4}; QoQ: (x_t - x_{t-1}) / x_{t-1}. Đơn vị: 'ratio' (thập phân, vd 0.10 = 10%).
   Nếu mẫu số <= 0 hoặc 0 < mẫu số < 1e9 (1 tỷ VND) -> status='not_meaningful', value=None, gắn warning ('non_positive_base' hoặc 'denominator_near_zero').
2. Chênh lệch tuyệt đối (delta): x_t - x_{t-4} ('VND'); chênh lệch điểm % (pp): r_t - r_{t-4} ('pp').
   Không dùng % tăng trưởng tương đối cho chỉ số tỷ lệ (biên LN, ROE, ROA) trừ khi câu hỏi nêu rõ số học.
3. Biên lợi nhuận gộp (gross_margin) = gross_profit / net_revenue; biên ròng (net_margin) = npat / net_revenue (cùng kỳ/cửa sổ).
4. ROE TTM (roe_ttm — cổ đông mẹ, mặc định GĐ2): tổng 4 quý liên tiếp (hoặc cả năm FY) npat_parent / trung bình 2 điểm equity_parent (đầu kỳ t-4 và cuối kỳ t).
   ROE tổng (roe_total — chỉ dùng khi câu hỏi nêu rõ tổng LNST / tổng VCSH gồm lợi ích CĐ không kiểm soát): dùng npat / trung bình equity_total.
   Nếu BẤT KỲ điểm VCSH nào <= 0 -> status='not_meaningful', value=None, warning code='negative_equity'.
   Nếu thiếu đầu kỳ hoặc bất kỳ quý TTM nào -> status='missing_data', value=None, warning code='missing_input'.
5. ROA TTM (roa_ttm) = tổng 4 quý (hoặc FY) npat / trung bình 2 điểm total_assets (t-4 và t).
6. Nợ/VCSH (liabilities_to_equity) = total_liabilities / equity_total (số dư cuối kỳ, đơn vị 'times'; ghi rõ không phải nợ vay/VCSH).
7. Lũy kế 9 tháng (9M): dùng dòng YTD Q3 nếu có, hoặc FY - Q4 nếu cùng phiên bản/phạm vi; không tự nội suy kỳ thiếu.
8. Ngân hàng (group == 'bank') KHÔNG có 'doanh thu thuần' (net_revenue): trả status='needs_clarification',
   candidates=['net_interest_income', 'total_operating_income'], warning code='bank_no_net_revenue'.
9. Câu hỏi mơ hồ kỳ/đơn vị -> status='needs_clarification' kèm candidates; lọc đúng dữ liệu nhưng không có mã nào thỏa -> status='empty_valid', answer_type='table', rows=[].
""".strip()


def _format_wide_period(year: int, quarter: int, period_type: str) -> str:
    if period_type in ("YTD", "FY"):
        if quarter == 4 or period_type == "FY":
            return f"FY{year}"
        return f"{quarter * 3}M{year}"
    return f"{year}Q{quarter}"


def normalize_wide_dataframe(
    wide_df: pd.DataFrame,
    *,
    as_of: str | None = None,
    version_policy: str = "latest_as_of",
) -> pd.DataFrame:
    """Chuẩn hóa bảng wide của TV1 (``fact_financials_wide_v1.0.csv``) về schema thống nhất của Phương pháp A.

    - Ánh xạ ``entity_group`` → ``group``, ``period_label`` → ``period``,
      ``consolidation_scope`` → ``scope`` (``parent`` → ``separate``).
    - Đồng bộ cặp tên cột ``net_income_total``/``npat`` và ``net_income_parent``/``npat_parent``.
    - Lọc theo thời gian ``as_of_date <= as_of`` (nếu có ``as_of``) để tránh rò rỉ tương lai.
    """
    if version_policy not in VERSION_POLICIES:
        raise ValueError(f"Unknown version policy: {version_policy}")
    if wide_df.empty:
        cols = list(WIDE_KEY_COLUMNS) + list(WIDE_METRIC_COLUMNS) + ["source_refs_json"]
        return pd.DataFrame(columns=cols)

    df = wide_df.copy()
    if "group" not in df.columns and "entity_group" in df.columns:
        df["group"] = df["entity_group"]
    if "period" not in df.columns and "period_label" in df.columns:
        df["period"] = df["period_label"]
    if "scope" not in df.columns and "consolidation_scope" in df.columns:
        df["scope"] = df["consolidation_scope"].map(
            lambda s: SCOPE_TO_TV2.get(str(s).strip().lower(), str(s).strip().lower())
        )
    if "source_refs_json" not in df.columns:
        df["source_refs_json"] = "{}"

    # Bảo đảm tương thích cả 2 tên cột LNST (TV1: net_income_*; TV2/A: npat*).
    if "npat" not in df.columns and "net_income_total" in df.columns:
        df["npat"] = df["net_income_total"]
    if "net_income_total" not in df.columns and "npat" in df.columns:
        df["net_income_total"] = df["npat"]
    if "npat_parent" not in df.columns and "net_income_parent" in df.columns:
        df["npat_parent"] = df["net_income_parent"]
    if "net_income_parent" not in df.columns and "npat_parent" in df.columns:
        df["net_income_parent"] = df["npat_parent"]

    for col_name in WIDE_METRIC_COLUMNS:
        if col_name not in df.columns:
            df[col_name] = None

    if "ticker" in df.columns:
        df["ticker"] = df["ticker"].astype(str).str.upper().str.strip()

    if as_of is not None and "as_of_date" in df.columns:
        cutoff = to_date(as_of)
        parsed_dates = df["as_of_date"].map(to_date)
        df = df[parsed_dates <= cutoff].reset_index(drop=True)

    # Snapshot v2.0 có thể chứa nhiều dòng phiên bản cho cùng một kỳ (số gốc + số trình bày lại):
    # giữ đúng một dòng/kỳ theo chính sách phiên bản (mặc định bản muộn nhất tới ngày hỏi).
    key = [c for c in ("ticker", "period", "period_type", "scope") if c in df.columns]
    if "as_of_date" in df.columns and len(key) == 4 and df.duplicated(subset=key).any():
        keep = "first" if version_policy == "original_as_of" else "last"
        priority = df.get("report_version", pd.Series(0, index=df.index)).replace(REPORT_VERSION_TO_INT)
        df = (df.assign(_d=df["as_of_date"].map(to_date), _v=pd.to_numeric(priority))
              .sort_values(["_d", "_v"], kind="stable")
              .drop_duplicates(subset=key, keep=keep).drop(columns=["_d", "_v"])
              .sort_values(key).reset_index(drop=True))

    return df


def build_wide_table(
    facts_df: pd.DataFrame,
    companies_df: pd.DataFrame,
    *,
    as_of: str | None = None,
) -> pd.DataFrame:
    """Chuyển bảng long ``fact_financials`` (chuẩn TV1 hoặc TV2) sang wide DataFrame cho Phương pháp A."""
    if "consolidation_scope" in facts_df.columns:
        facts_tv2 = to_fact_store_facts(facts_df)
    else:
        facts_tv2 = facts_df.copy()

    if "group" not in companies_df.columns and "entity_group" in companies_df.columns:
        companies_tv2 = to_fact_store_companies(companies_df)
    else:
        companies_tv2 = companies_df.copy()

    cols = list(WIDE_KEY_COLUMNS) + list(WIDE_METRIC_COLUMNS) + ["source_refs_json"]
    if facts_tv2.empty or companies_tv2.empty:
        return pd.DataFrame(columns=cols)

    work = facts_tv2.copy()
    work["ticker"] = work["ticker"].astype(str).str.upper().str.strip()
    work["as_of_date_parsed"] = work["as_of_date"].map(to_date)

    if as_of is not None:
        cutoff = to_date(as_of)
        work = work[work["as_of_date_parsed"] <= cutoff]

    if work.empty:
        return pd.DataFrame(columns=cols)

    dedup_key = [
        "ticker",
        "fiscal_year",
        "fiscal_quarter",
        "period_type",
        "item_code",
        "scope",
    ]
    work = work.sort_values(["as_of_date_parsed", "report_version"], ascending=[True, True])
    work = work.drop_duplicates(subset=dedup_key, keep="last").reset_index(drop=True)

    group_map = {
        str(r["ticker"]).upper().strip(): str(r["group"]).strip()
        for r in companies_tv2.to_dict("records")
    }
    work = work[work["ticker"].isin(group_map)].copy()
    if work.empty:
        return pd.DataFrame(columns=cols)

    work["wide_col"] = work["item_code"].map(lambda c: TV2_TO_WIDE_COLUMN.get(str(c), str(c)))

    row_keys = ["ticker", "scope", "fiscal_year", "fiscal_quarter", "period_type"]
    records: list[dict[str, Any]] = []
    for key_vals, grp in work.groupby(row_keys, sort=True):
        ticker, scope, fy, fq, ptype = key_vals
        row: dict[str, Any] = {
            "ticker": ticker,
            "group": group_map[ticker],
            "scope": scope,
            "fiscal_year": int(fy),
            "fiscal_quarter": int(fq),
            "period_type": str(ptype),
            "period": _format_wide_period(int(fy), int(fq), str(ptype)),
            "as_of_date": max(str(x) for x in grp["as_of_date"]),
            "report_version": int(grp["report_version"].max()),
        }
        for col_name in WIDE_METRIC_COLUMNS:
            row[col_name] = None
        refs: dict[str, str] = {}
        for item in grp.to_dict("records"):
            wcol = str(item["wide_col"])
            if wcol in row:
                row[wcol] = float(item["value"])
                refs[wcol] = str(item["source_ref"])
        # Giữ đồng bộ cả 2 tên cột LNST trong bản wide tự dựng.
        if row["net_income_total"] is None and row["npat"] is not None:
            row["net_income_total"] = row["npat"]
        if row["net_income_parent"] is None and row["npat_parent"] is not None:
            row["net_income_parent"] = row["npat_parent"]
        row["source_refs_json"] = json.dumps(refs, ensure_ascii=False, sort_keys=True)
        records.append(row)

    out_df = pd.DataFrame(records, columns=cols)
    return out_df.sort_values(
        ["ticker", "fiscal_year", "fiscal_quarter", "period_type"]
    ).reset_index(drop=True)
