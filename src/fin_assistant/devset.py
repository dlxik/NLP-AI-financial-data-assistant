"""Dựng ``FactStore`` cho tập Dev Giai đoạn 2 (TV4 bàn giao) để TV2 chạy B0 / C / truy vấn chẩn đoán.

Tập Dev xuất bằng ``node benchmark/phase2/export-dev.mjs`` gồm:

- ``questions.json``: câu hỏi; câu giả lập (``SYN_*``) mang theo ``inputs`` = bảng số được cấp.
- ``source-table.json``: 80 ô chép từ 5 PDF thật (FPT, HPG, MWG, VCB, TCB), dùng chung cho mọi câu thật.

Module này chỉ **đổi hình thức** sang hợp đồng dữ liệu của ``FactStore``; không tính chỉ số, không
suy ra ô nào bảng không có (vd không tự lấy lũy kế 9 tháng trừ 6 tháng để ra quý 3 — việc quy đổi
YTD→Q thuộc ETL của TV1). Không đọc Gold.

Quy ước:

- Số cả năm của chỉ tiêu ``flow`` → dòng ``YTD`` quý 4; số dư tại ngày cuối năm → dòng ``Q`` quý 4.
- ``as_of_date`` = :data:`DEV_AS_OF` cho mọi ô: ngày công bố lịch sử chưa được TV4 xác minh, nên tập
  Dev **không** dùng để kiểm thử point-in-time (README của ``benchmark/phase2``).
- Bảng giả lập không nói rõ loại "biên lợi nhuận" (D203/D204): biên được dựng bằng cả lợi nhuận gộp
  và LNST trên cùng doanh thu, để mọi cách hiểu "biên" đều đọc ra đúng con số của bảng.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from .semantic.catalog import BANK, ITEMS, NON_FINANCIAL
from .semantic.store import FactStore

DEV_AS_OF = "2026-11-22"
"""Ngày công bố quy ước cho ô Dev (≤ mọi ``question_date`` của Dev, = ngày lấy bằng chứng pilot)."""

SYNTHETIC_YEAR = 2024
SYNTHETIC_REVENUE_BASE = 100_000_000_000.0
"""Doanh thu quy ước khi bảng giả lập chỉ cho tỷ lệ biên (D203/D204)."""

PILOT_GROUPS = {"FPT": NON_FINANCIAL, "HPG": NON_FINANCIAL, "MWG": NON_FINANCIAL, "VCB": BANK, "TCB": BANK}

# Khóa ô trong source-table.json: <trường><2 số cuối năm>, vd "npat_parent24", "nci_equity23".
SOURCE_KEY_RE = re.compile(r"^(?P<field>[a-z_]+?)(?P<yy>\d{2})$")
SOURCE_FIELDS: dict[str, str] = {
    "revenue": "IS.NET_REVENUE",
    "gross_profit": "IS.GROSS_PROFIT",
    "npat": "IS.NPAT",
    "npat_parent": "IS.NPAT_PARENT",
    "assets": "BS.TOTAL_ASSETS",
    "liabilities": "BS.TOTAL_LIABILITIES",
    "equity": "BS.EQUITY_TOTAL",
    "nci_equity": "BS.NCI",
    "bank_nii": "IS.BANK_NII",
    "bank_toi": "IS.BANK_TOI",
    "bank_interest_income": "IS.BANK_INTEREST_INCOME",
}


class DevDataError(ValueError):
    """Ô Dev không đổi được sang hợp đồng dữ liệu (cần TV4 xem lại bản xuất)."""


def parse_source_key(key: str) -> tuple[str, int]:
    """``"npat_parent24"`` → ``("IS.NPAT_PARENT", 2024)``."""
    m = SOURCE_KEY_RE.match(key)
    if not m or m.group("field") not in SOURCE_FIELDS:
        raise DevDataError(f"không ánh xạ được khóa ô nguồn: {key!r}")
    return SOURCE_FIELDS[m.group("field")], 2000 + int(m.group("yy"))


def _row(ticker: str, item_code: str, year: int, quarter: int, period_type: str, value: float,
         source_ref: str, report_version: int = 1) -> dict[str, Any]:
    item = ITEMS[item_code]
    return {
        "ticker": ticker.upper(),
        "fiscal_year": year,
        "fiscal_quarter": quarter,
        "period_type": period_type,
        "item_code": item_code,
        "item_type": item.item_type,
        "value": float(value),
        "unit": item.unit,
        "scope": "consolidated",
        "as_of_date": DEV_AS_OF,
        "report_version": report_version,
        "source_ref": source_ref,
        "is_restated": False,
        "derived_from": "",
    }


def _year_end(item_code: str) -> tuple[int, str]:
    """(quý, period_type) của số cả năm / số dư cuối năm."""
    return (4, "YTD") if ITEMS[item_code].item_type == "flow" else (4, "Q")


def source_table_facts(cells: Iterable[dict[str, Any]]) -> pd.DataFrame:
    """80 ô của ``source-table.json`` → bảng facts theo hợp đồng ``FactStore``."""
    rows = []
    for cell in cells:
        item_code, year = parse_source_key(str(cell["key"]))
        quarter, period_type = _year_end(item_code)
        ref = cell.get("source_ref") or {}
        source_ref = (f"{ref.get('document_id')}#page={ref.get('page')};cell={ref.get('cell')};"
                      f"version={ref.get('report_version')};sha256={ref.get('document_sha256')}")
        rows.append(_row(str(cell["ticker"]), item_code, year, quarter, period_type,
                         float(cell["value_vnd"]), source_ref))
    return pd.DataFrame(rows)


def _syn(ticker: str, item_code: str, year: int, quarter: int, period_type: str, value: Any,
         qid: str, field: str) -> dict[str, Any] | None:
    if value is None:  # ô bị che trong đề → không có dòng (thiếu dữ liệu thật sự)
        return None
    return _row(ticker, item_code, year, quarter, period_type, float(value), f"synthetic:{qid}#{field}")


def synthetic_facts(question_id: str, inputs: dict[str, Any]) -> pd.DataFrame:
    """Bảng giả lập trong ``inputs`` của một câu Dev → facts. Hình dạng không nhận ra → lỗi."""
    rev, y = "IS.NET_REVENUE", SYNTHETIC_YEAR
    rows: list[dict[str, Any] | None] = []
    t = str(inputs.get("ticker", "")).upper()
    keys = set(inputs)

    if "rows" in inputs:  # bảng nhiều mã: base = cùng kỳ năm trước của period
        cur_y, cur_q = int(inputs["period"][:4]), int(inputs["period"][-1])
        base_y, base_q = int(inputs["base_period"][:4]), int(inputs["base_period"][-1])
        for r in inputs["rows"]:
            rows.append(_syn(r["ticker"], rev, cur_y, cur_q, "Q", r.get("current"), question_id, "current"))
            rows.append(_syn(r["ticker"], rev, base_y, base_q, "Q", r.get("base"), question_id, "base"))
    elif "npat_quarters" in inputs:  # ROE: LNST 4 quý + VCSH đầu/cuối kỳ
        end_y, end_q = int(inputs["period"][:4]), int(inputs["period"][-1])
        parent = inputs.get("basis") == "parent_shareholders"
        npat_code = "IS.NPAT_PARENT" if parent else "IS.NPAT"
        eq_code = "BS.EQUITY_PARENT" if parent else "BS.EQUITY_TOTAL"
        from .semantic.periods import Period
        end = Period(end_y, end_q)
        for i, v in enumerate(inputs["npat_quarters"]):
            p = end.shift(i - 3)
            rows.append(_syn(t, npat_code, p.year, p.quarter, "Q", v, question_id, f"npat_quarters[{i}]"))
        start = end.shift(-4)
        rows.append(_syn(t, eq_code, start.year, start.quarter, "Q", inputs.get("equity_start"),
                         question_id, "equity_start"))
        rows.append(_syn(t, eq_code, end.year, end.quarter, "Q", inputs.get("equity_end"),
                         question_id, "equity_end"))
    elif {"margin2023", "margin2024"} <= keys:
        for year, field in ((2023, "margin2023"), (2024, "margin2024")):
            margin = inputs[field]
            rows.append(_syn(t, rev, year, 4, "YTD", SYNTHETIC_REVENUE_BASE, question_id, f"{field}:revenue"))
            for code in ("IS.GROSS_PROFIT", "IS.NPAT"):
                rows.append(_syn(t, code, year, 4, "YTD", margin * SYNTHETIC_REVENUE_BASE, question_id, field))
    elif {"net_interest_income", "total_operating_income"} <= keys:
        rows.append(_syn(t, "IS.BANK_NII", y, 4, "YTD", inputs["net_interest_income"], question_id,
                         "net_interest_income"))
        rows.append(_syn(t, "IS.BANK_TOI", y, 4, "YTD", inputs["total_operating_income"], question_id,
                         "total_operating_income"))
    elif {"previous_year_Q3", "current_Q2", "current_Q3"} <= keys:
        rows.append(_syn(t, rev, y - 1, 3, "Q", inputs["previous_year_Q3"], question_id, "previous_year_Q3"))
        rows.append(_syn(t, rev, y, 2, "Q", inputs["current_Q2"], question_id, "current_Q2"))
        rows.append(_syn(t, rev, y, 3, "Q", inputs["current_Q3"], question_id, "current_Q3"))
    elif inputs.get("item_type") == "stock":  # số dư VCSH cổ đông mẹ cuối các quý
        for q in (1, 2, 3, 4):
            if f"Q{q}" in inputs:
                rows.append(_syn(t, "BS.EQUITY_PARENT", y, q, "Q", inputs[f"Q{q}"], question_id, f"Q{q}"))
    elif {"YTD6M", "YTD9M"} & keys and not {"Q1", "Q2", "Q3"} & keys:
        for q, field in ((2, "YTD6M"), (3, "YTD9M")):
            if field in inputs:
                rows.append(_syn(t, rev, y, q, "YTD", inputs[field], question_id, field))
    elif {"Q4", "FY"} <= keys:
        rows.append(_syn(t, rev, y, 4, "Q", inputs["Q4"], question_id, "Q4"))
        rows.append(_syn(t, rev, y, 4, "YTD", inputs["FY"], question_id, "FY"))
    elif {"Q1", "Q2", "Q3"} & keys:
        year = int(inputs.get("year", y))
        for q in (1, 2, 3, 4):
            if f"Q{q}" in inputs:
                rows.append(_syn(t, rev, year, q, "Q", inputs[f"Q{q}"], question_id, f"Q{q}"))
        if "YTD9M" in inputs:
            rows.append(_syn(t, rev, year, 3, "YTD", inputs["YTD9M"], question_id, "YTD9M"))
    elif {"current", "base"} <= keys:
        # "năm 2024 … YoY" (D215) → số cả năm; còn lại là quý 3 (D212)
        q, pt = (4, "YTD") if question_id in _ANNUAL_PAIR_IDS else (3, "Q")
        rows.append(_syn(t, rev, y, q, pt, inputs["current"], question_id, "current"))
        rows.append(_syn(t, rev, y - 1, q, pt, inputs["base"], question_id, "base"))
    else:
        raise DevDataError(f"{question_id}: không nhận ra hình dạng bảng giả lập {sorted(keys)}")
    return pd.DataFrame([r for r in rows if r is not None])


# Bảng {current, base} không ghi kỳ; kỳ nằm trong câu hỏi. Câu nói "năm 2024" → số cả năm.
_ANNUAL_PAIR_IDS = frozenset({"D215"})


def companies_for(tickers: Iterable[str]) -> pd.DataFrame:
    rows = []
    for t in sorted({str(x).upper() for x in tickers}):
        group = PILOT_GROUPS.get(t) or (BANK if "BANK" in t else NON_FINANCIAL)
        rows.append({"ticker": t, "group": group, "scope": "consolidated"})
    return pd.DataFrame(rows)


class DevStores:
    """Chọn ``FactStore`` cho từng câu Dev: câu thật dùng chung bảng 80 ô; câu giả lập dùng bảng riêng."""

    def __init__(self, source_cells: list[dict[str, Any]]) -> None:
        facts = source_table_facts(source_cells)
        self.real = FactStore(facts, companies_for(PILOT_GROUPS))
        self._cache: dict[str, FactStore] = {}

    @classmethod
    def from_dir(cls, dev_dir: Path | str) -> "DevStores":
        cells = json.loads((Path(dev_dir) / "source-table.json").read_text(encoding="utf-8"))
        return cls(cells)

    def store_for(self, question: dict[str, Any]) -> FactStore:
        inputs = question.get("inputs")
        if not inputs:
            return self.real
        qid = str(question.get("question_id") or question["id"])
        if qid not in self._cache:
            facts = synthetic_facts(qid, inputs)
            tickers = set(facts["ticker"]) if not facts.empty else set()
            if inputs.get("ticker"):
                tickers.add(str(inputs["ticker"]))
            self._cache[qid] = FactStore(facts, companies_for(tickers))
        return self._cache[qid]


def load_dev_questions(dev_dir: Path | str) -> list[dict[str, Any]]:
    """``questions.json`` của bản xuất Dev; từ chối nếu lẫn câu không thuộc Dev."""
    questions = json.loads((Path(dev_dir) / "questions.json").read_text(encoding="utf-8"))
    bad = [q.get("id") for q in questions if not str(q.get("id", "")).startswith("D")]
    if bad:
        raise DevDataError(f"bản xuất Dev có câu không thuộc Dev: {bad}")
    return questions
