"""Tạo bảng wide format chuẩn hóa và đặc tả văn bản cho Phương pháp A (TV3 — Giai đoạn 2)."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from fin_assistant.etl.semantic_adapter import (
    TV1_TO_TV2_ITEM_CODE,
    to_fact_store_companies,
    to_fact_store_facts,
)
from fin_assistant.semantic.periods import to_date


# Ánh xạ ngược TV2 item_code -> tên cột chuẩn dễ đọc trong bảng wide cho Phương pháp A.
TV2_TO_WIDE_COLUMN: dict[str, str] = {v: k for k, v in TV1_TO_TV2_ITEM_CODE.items()}

WIDE_METRIC_COLUMNS: tuple[str, ...] = (
    "net_revenue",
    "gross_profit",
    "npat",
    "npat_parent",
    "total_assets",
    "total_liabilities",
    "equity_total",
    "nci",
    "equity_parent",
    "bank_interest_income",
    "net_interest_income",
    "total_operating_income",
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
  * ticker (str): mã cổ phiếu (vd 'FPT', 'HPG', 'MWG', 'VCB', 'TCB').
  * group (str): 'non_financial' (phi tài chính) hoặc 'bank' (ngân hàng).
  * scope (str): 'consolidated' (hợp nhất) hoặc 'separate' (riêng).
  * fiscal_year (int), fiscal_quarter (int, 1..4).
  * period_type (str): 'Q' (với chỉ tiêu flow là số quý đơn lẻ; với chỉ tiêu stock là số dư cuối quý)
    hoặc 'YTD' (lũy kế từ đầu năm tài chính, chỉ áp dụng cho chỉ tiêu flow).
  * period (str): 'YYYYQn' khi period_type=='Q' (vd '2024Q4'), 'FY<YYYY>' khi YTD Q4 ('FY2024'),
    '9M<YYYY>' khi YTD Q3 ('9M2024'), '6M<YYYY>' khi YTD Q2.
  * as_of_date (str YYYY-MM-DD): ngày công bố báo cáo.
  * report_version (int): số phiên bản báo cáo tăng dần.
  * source_refs_json (str): JSON ánh xạ tên cột -> tọa độ ô số nguồn trên BCTC gốc.
- Cột chỉ tiêu tài chính (float VND hoặc NaN nếu không có):
  * Phi tài chính: net_revenue (doanh thu thuần), gross_profit (lợi nhuận gộp), total_liabilities (nợ phải trả).
  * Chung cả 2 nhóm: npat (LNST toàn bộ), npat_parent (LNST cổ đông công ty mẹ),
    total_assets (tổng tài sản), equity_total (tổng VCSH), nci (lợi ích CĐ không kiểm soát),
    equity_parent (VCSH cổ đông mẹ = equity_total - nci).
  * Ngân hàng: bank_interest_income (thu nhập lãi và tương tự), net_interest_income (NII - thu nhập lãi thuần),
    total_operating_income (TOI - tổng thu nhập hoạt động).

QUY TẮC TÍNH CÔNG THỨC & SỐ LIỆU KHÓ (bằng văn bản):
1. Tăng trưởng YoY: (x_t - x_{t-4}) / x_{t-4}; QoQ: (x_t - x_{t-1}) / x_{t-1}. Đơn vị kết quả: 'ratio' (thập phân, vd 0.10 = 10%).
   Nếu mẫu số <= 0 hoặc 0 < mẫu số < 1e9 (1 tỷ VND) -> status='not_meaningful', value=None, gắn warning ('non_positive_base' hoặc 'denominator_near_zero').
2. Chênh lệch tuyệt đối (delta): x_t - x_{t-4} (đơn vị 'VND'); chênh lệch điểm % (pp): r_t - r_{t-4} (đơn vị 'pp').
3. Biên lợi nhuận gộp (gross_margin) = gross_profit / net_revenue; biên ròng (net_margin) = npat / net_revenue (cùng kỳ/cửa sổ).
4. ROE TTM (roe_ttm — cổ đông mẹ, mặc định GĐ2): tổng 4 quý liên tiếp npat_parent / trung bình 2 điểm equity_parent (cuối quý t-4 và cuối quý t), hoặc dùng số năm FY khi tính từ báo cáo năm.
   ROE tổng (roe_total): tổng 4 quý (hoặc FY) npat / trung bình 2 điểm equity_total.
   Nếu BẤT KỲ điểm VCSH nào <= 0 -> status='not_meaningful', value=None, warning code='negative_equity'.
   Nếu thiếu đầu kỳ hoặc bất kỳ quý TTM nào -> status='missing_data', value=None, warning code='missing_input'.
5. ROA TTM (roa_ttm) = tổng 4 quý npat / trung bình 2 điểm total_assets (t-4 và t).
6. Nợ/VCSH (liabilities_to_equity) = total_liabilities / equity_total (số dư cuối kỳ, đơn vị 'times').
7. Lũy kế 9 tháng (9M) nếu không có dòng YTD Q3 có thể tính = FY - Q4 nếu có đủ 2 ô cùng năm; không tự nội suy kỳ thiếu.
8. Ngân hàng (group == 'bank') KHÔNG có 'doanh thu thuần' (net_revenue): trả status='needs_clarification',
   candidates=['net_interest_income', 'total_operating_income'], warning code='bank_no_net_revenue'.
9. Câu hỏi mơ hồ kỳ/đơn vị -> status='needs_clarification' kèm candidates; lọc đúng dữ liệu nhưng không có mã nào thỏa -> status='empty_valid', answer_type='table', rows=[].
""".strip()


def _format_wide_period(year: int, quarter: int, period_type: str) -> str:
    if period_type == "YTD":
        if quarter == 4:
            return f"FY{year}"
        return f"{quarter * 3}M{year}"
    return f"{year}Q{quarter}"


def build_wide_table(
    facts_df: pd.DataFrame,
    companies_df: pd.DataFrame,
    *,
    as_of: str | None = None,
) -> pd.DataFrame:
    """Chuyển bảng long ``fact_financials`` (chuẩn TV1 hoặc TV2) sang wide DataFrame cho Phương pháp A.

    Tuân thủ quy tắc thời gian T1–T2:
    - Chỉ giữ dòng có ``as_of_date <= as_of`` (nếu ``as_of`` được truyền).
    - Với mỗi ô ``(ticker, fiscal_year, fiscal_quarter, period_type, item_code, scope)``,
      lấy phiên bản có ``(as_of_date, report_version)`` mới nhất.
    """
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

    # Quy tắc T2: chọn phiên bản công bố muộn nhất tới ngày hỏi.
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
        row["source_refs_json"] = json.dumps(refs, ensure_ascii=False, sort_keys=True)
        records.append(row)

    out_df = pd.DataFrame(records, columns=cols)
    return out_df.sort_values(
        ["ticker", "fiscal_year", "fiscal_quarter", "period_type"]
    ).reset_index(drop=True)
