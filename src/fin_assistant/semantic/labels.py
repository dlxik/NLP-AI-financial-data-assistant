"""Nhãn dùng chung giữa Semantic Layer và Output Contract v0.1 (TV3) / bộ chấm (TV5).

Nội bộ thư viện dùng nhãn hiển thị ``Q4/2024`` và mã chỉ số kèm cửa sổ (``net_revenue_ytd_yoy``).
Output Contract và Gold TV4 dùng nhãn **kỳ ngữ nghĩa** — cửa sổ thời gian nằm ở kỳ, không nằm ở
tên chỉ số:

=====================================  ===================  =====================================
Trường hợp                             Nhãn kỳ              Ví dụ chỉ số
=====================================  ===================  =====================================
flow, quý đơn lẻ                       ``2024Q4``           ``net_revenue``, ``net_revenue_yoy``
flow, lũy kế cả năm (YTD Q4)           ``FY2024``           ``net_revenue``, ``net_revenue_yoy``
flow, lũy kế n tháng (YTD Q1–Q3)       ``9M2024``           ``net_revenue``
flow 4 quý / tỷ số TTM (ROE, ROA)      ``TTM@2024-12-31``   ``roe_total``, ``roe_ttm``
số dư (stock), tỷ số số dư             ``2024-12-31``       ``equity_parent``
=====================================  ===================  =====================================

Bảng này khớp quy ước kỳ của ``benchmark/phase1/evaluation/gold.json`` (TV4); đây là đề xuất của
TV2 để chốt cùng TV3/TV5, xem ``docs/specs/b0-dac-ta.md`` mục 7.1.
"""

from __future__ import annotations

import re

from .catalog import ITEMS, METRICS, STOCK, WINDOW_Q, WINDOW_TTM, WINDOW_YTD, parse_transform
from .periods import Period

_YTD_LABEL = re.compile(r"^YTD\s+(?P<label>.+)$")

# Mã ứng viên làm rõ dùng từ vựng khoản mục của TV1 (``fact_financials.item_code``) — đề xuất
# trong ``benchmark/phase1/evaluation/README.md``; chờ TV5 chốt. Mã không có ở đây giữ nguyên.
CANDIDATE_TOKENS: dict[str, str] = {
    "bank_nii": "net_interest_income",
    "bank_toi": "total_operating_income",
}


def contract_metric(metric: str, transform: str | None) -> str:
    """Tên chỉ số theo contract: chỉ số gốc + phép so sánh; cửa sổ chuyển sang nhãn kỳ."""
    t = parse_transform(transform)
    parts = [metric]
    if t.delta:
        return f"{metric}_delta"
    if t.change:
        parts.append(t.change)
        if t.pp:
            parts.append("pp")
    return "_".join(parts)


def window_period_label(period: Period, window: str) -> str:
    """Nhãn kỳ của một giá trị flow theo cửa sổ."""
    if window == WINDOW_YTD:
        return f"FY{period.year}" if period.quarter == 4 else f"{period.quarter * 3}M{period.year}"
    if window == WINDOW_TTM:
        return f"TTM@{period.end_date().isoformat()}"
    return str(period)


def answer_period_label(metric: str, period: Period, window: str = WINDOW_Q) -> str:
    """Nhãn kỳ của kết quả một chỉ số (``metric`` là id trong danh mục, không kèm cửa sổ)."""
    kind = METRICS[metric].kind
    if kind == "ratio_ttm":
        return f"TTM@{period.end_date().isoformat()}"
    if kind in (STOCK, "ratio_stock"):
        return period.end_date().isoformat()
    return window_period_label(period, window)


def input_period_label(item_code: str, label: str) -> str:
    """Nhãn kỳ của một ô số đầu vào (``InputRef.period`` dạng ``Q4/2024`` hoặc ``YTD Q4/2024``)."""
    ytd = _YTD_LABEL.match(label)
    period = Period.parse(ytd.group("label") if ytd else label)
    if ytd:
        return window_period_label(period, WINDOW_YTD)
    item = ITEMS.get(item_code)
    if item is not None and item.item_type == STOCK:
        return period.end_date().isoformat()
    return str(period)


# Cảnh báo về **một ô số** cụ thể (thiếu / chưa công bố): ô luôn là số quý hoặc số dư cuối quý,
# nên giữ nhãn quý/ngày, không áp cửa sổ của câu hỏi.
CELL_LEVEL_CODES = frozenset({"missing_input", "not_yet_published"})


def warning_period_label(label: str | None, *, code: str, item_code: str | None, metric: str | None,
                         window: str = WINDOW_Q) -> str | None:
    """Nhãn kỳ trong cảnh báo.

    - số dư (stock) → ngày cuối kỳ (``2023-12-31``);
    - cảnh báo thiếu ô flow → quý (``2024Q1``);
    - cảnh báo cấp phép tính (vd ``bank_no_net_revenue``, ``non_positive_base``) → nhãn theo cửa sổ
      của câu hỏi (``FY2024``) hoặc ``TTM@…`` với tỷ số TTM khi cảnh báo không gắn khoản mục.
    """
    if not label:
        return label
    ytd = _YTD_LABEL.match(label)
    try:
        period = Period.parse(ytd.group("label") if ytd else label)
    except ValueError:
        return label
    if ytd:
        return window_period_label(period, WINDOW_YTD)
    item = ITEMS.get(item_code or "")
    if item is not None and item.item_type == STOCK:
        return period.end_date().isoformat()
    if code in CELL_LEVEL_CODES:
        return str(period)
    if item is None and metric in METRICS:
        return answer_period_label(metric, period, window)
    return window_period_label(period, window)


def candidate_token(candidate: str) -> str:
    return CANDIDATE_TOKENS.get(candidate, candidate)
