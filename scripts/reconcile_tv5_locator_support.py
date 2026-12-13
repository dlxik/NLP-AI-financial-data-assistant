# -*- coding: utf-8 -*-
"""Reconcile TV1's 100-sample locator ledger with TV5's independent PDF review.

This is an additive, read-only reconciliation for the Phase 2 gate. It does not
modify the locked sample, Snapshot v1.0, the delivered five-case annex, the GAS
Q1 trace, or the frozen Phase 1 PDF archive manifest.

Inputs
------
- ``runs/tv5-audit/chi-locked-20261206/sample-100.json`` (locked sample)
- ``runs/tv5-audit/locked-rebuild-20261206/bang-doi-chieu-100-mau-locked.csv``
- ``runs/tv5-audit/linh-handoff-20261207/tv5-audit-100-linh-20261207.csv``
- ``runs/tv5-audit/five-cases-20261207/five-case-evidence.csv``
- ``runs/tv5-audit/page-locator-candidates-locked.json``

Outputs (with ``--write``)
--------------------------
- ``runs/tv5-audit/locator-reconciliation-20261213/`` (private detail package)
- ``data/reference/tv1_locator_reconciliation_v0.1.json`` (public aggregate)

Usage
-----
    python scripts/reconcile_tv5_locator_support.py --check
    python scripts/reconcile_tv5_locator_support.py --write
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
LOCKED_SAMPLE = ROOT / "runs/tv5-audit/chi-locked-20261206/sample-100.json"
BASE_LEDGER = ROOT / "runs/tv5-audit/locked-rebuild-20261206/bang-doi-chieu-100-mau-locked.csv"
TV5_AUDIT = ROOT / "runs/tv5-audit/linh-handoff-20261207/tv5-audit-100-linh-20261207.csv"
FIVE_CASE_EVIDENCE = ROOT / "runs/tv5-audit/five-cases-20261207/five-case-evidence.csv"
OCR_CANDIDATES = ROOT / "runs/tv5-audit/page-locator-candidates-locked.json"
OUT_DIR = ROOT / "runs/tv5-audit/locator-reconciliation-20261213"
PUBLIC_SUMMARY = ROOT / "data/reference/tv1_locator_reconciliation_v0.1.json"

LOCKED_SHA256 = "54ed9eb451fb52a87aa951facfaa7e524b8de93542c5fbfd6fa3fff724fb6220"
SNAPSHOT_SHA256 = "f883d64e41e8ae789c956a0a14464994830f56492feb8a3c756b6a68b4b19352"
RAW_SNAPSHOT_SHA256 = "65ebc43b20056d034ba05946d68c67a841d74e0a8a2181e262d9cfdf4fe03f58"
PHASE1_ARCHIVE_LF_SHA256 = "0190723241f752fcfede97006d01efb0b565b1c69d6f469446e228a3d6870771"

SNAPSHOT_LONG = ROOT / "data/snapshots/v1.0/fact_financials_vn30_v1.0.csv"
SNAPSHOT_RAW = ROOT / "data/snapshots/v1.0/raw_statements_v1.0.csv"
PHASE1_ARCHIVE = ROOT / "data/reference/phase1_pdf_archive_v0.3.csv"

RECONCILED_AT = "2026-12-13"
TV5_CHECKED_AT = "2026-12-07"

TEMPLATE_FIELDS = [
    "sample_id",
    "fact_id",
    "ticker",
    "entity_group",
    "statement_type",
    "item_code",
    "fiscal_period",
    "period_type",
    "value_type",
    "expected_value",
    "observed_value",
    "unit",
    "source_report_id",
    "source_ref",
    "derived_from",
    "absolute_error",
    "relative_error",
    "pass",
    "error_class",
    "auditor",
    "evidence_note",
    "checked_at",
]

EXTRA_FIELDS = [
    "verification_status",
    "audit_method",
    "locator_source",
    "line_locator_basis",
    "line_locator_status",
    "pdf_page",
    "printed_page",
    "line_code",
    "line_label",
    "secondary_source_report_id",
    "secondary_source_url",
    "secondary_pdf_page",
    "secondary_printed_page",
    "secondary_line_code",
    "secondary_line_label",
    "pdf_path_workspace",
    "pdf_sha256",
    "source_url",
    "as_of_date",
    "report_date",
    "date_delta_days",
    "date_status",
    "pit_cutoff_conservative",
    "line_code_expected",
    "locator_note",
    "reconciled_at",
]

CASE_OVERRIDES: dict[str, dict[str, Any]] = {
    "TV5-024": {
        "observed_value": "27328893752885",
        "absolute_error": "1",
        "pass": "FALSE",
        "error_class": "vendor_1_dong",
        "verification_status": "flagged_vendor_1_dong",
        "audit_method": "equity_total_minus_nci",
        "locator_source": "tv1_five_case",
        "line_locator_basis": "human_five_case",
        "pdf_page": "5",
        "printed_page": "3",
        "line_code": "400, 429",
        "line_label": "Vốn chủ sở hữu - Lợi ích cổ đông không kiểm soát",
        "evidence_note": (
            "POW 2020Q1 PDF p5/in3: equity_total 29.894.040.301.554 - NCI "
            "2.565.146.548.669 = 27.328.893.752.885 VND. VCI raw bsa210 is "
            "2.565.146.548.668, one VND lower, so the locked value "
            "27.328.893.752.886 is a vendor 1-VND difference, not a version "
            "change. Five-case annex classification: source_data_1_dong; "
            "reconciliation label: vendor_1_dong."
        ),
        "locator_note": "Manual five-case evidence; page/line from high-resolution crop.",
    },
    "TV5-049": {
        "observed_value": "81060866000000",
        "pass": "FALSE",
        "error_class": "version_mismatch",
        "verification_status": "flagged_version_mismatch",
        "audit_method": "direct_pdf_original",
        "locator_source": "tv1_five_case",
        "line_locator_basis": "human_five_case",
        "pdf_page": "12",
        "printed_page": "8",
        "line_code": "",
        "line_label": "Tổng thu nhập hoạt động",
        "evidence_note": (
            "BID FY2024 audited PDF p12/in8: 81.060.866 million VND. The locked "
            "81.096.615 million VND matches the FY2024 restated comparative in "
            "the FY2025 audited PDF p12/in8, signed 2026-03-27, after "
            "as_of_date=2025-03-29. Policy label preserved: version_mismatch."
        ),
        "locator_note": "Manual five-case evidence; secondary FY2025 restated PDF recorded.",
        "secondary_source_report_id": "BID_FY2025_CONSOL_AUDITED",
        "secondary_source_url": "https://static2.vietstock.vn/vietstock/2026/3/31/20260330___bid___cbtt_bctc_hn_2025.pdf",
        "secondary_pdf_page": "12",
        "secondary_printed_page": "8",
        "secondary_line_code": "",
        "secondary_line_label": "Tổng thu nhập hoạt động",
    },
    "TV5-054": {
        "observed_value": "3706530073832",
        "pass": "FALSE",
        "error_class": "source_unverified",
        "verification_status": "flagged_source_unverified",
        "audit_method": "derived_6m_reviewed_minus_q1_original",
        "locator_source": "tv1_five_case",
        "line_locator_basis": "human_five_case",
        "pdf_page": "18",
        "printed_page": "9",
        "line_code": "20",
        "line_label": "Lưu chuyển tiền thuần từ hoạt động kinh doanh",
        "evidence_note": (
            "GAS 2023Q2: 6M reviewed PDF p18/in9 code 20 6.530.977.941.829 - "
            "Q1 original PDF p7/in4 code 20 2.824.447.867.997 = "
            "3.706.530.073.832. Locked 3.705.638.037.251 is not matched by any "
            "available VCI/PDF Q2 value; the Q2 original July release p7/in4 "
            "code 20 is 6.405.075.867.039 (a 6M total), and VCI Q1+Q2 gives "
            "6.530.085.905.248, 892.036.581 below the reviewed 6M. Policy label "
            "preserved: source_unverified."
        ),
        "locator_note": "Manual five-case evidence; Q1 original and Q2 July PDFs are contrast sources.",
        "secondary_source_report_id": "GAS_2023Q1_CONSOL_ORIGINAL",
        "secondary_source_url": "http://static2.vietstock.vn/data/HOSE/2023/BCTC/VN/QUY%201/GAS_Baocaotaichinh_Q1_2023_Hopnhat.pdf",
        "secondary_pdf_page": "7",
        "secondary_printed_page": "4",
        "secondary_line_code": "20",
        "secondary_line_label": "Lưu chuyển tiền thuần từ hoạt động kinh doanh",
    },
    "TV5-095": {
        "observed_value": "3846485209609",
        "absolute_error": "6915460261",
        "pass": "FALSE",
        "error_class": "version_mismatch",
        "verification_status": "flagged_version_mismatch",
        "audit_method": "direct_pdf_original",
        "locator_source": "tv1_five_case",
        "line_locator_basis": "human_five_case",
        "pdf_page": "8",
        "printed_page": "6",
        "line_code": "429",
        "line_label": "Lợi ích cổ đông không kiểm soát",
        "evidence_note": (
            "GVR 2020Q2 original PDF p8/in6 code 429 NCI 3.846.485.209.609 VND. "
            "The locked 3.853.400.669.870 matches the reviewed 6M2020 PDF "
            "p9/in7 code 429, signed 2020-08-22 and published after "
            "as_of_date=2020-07-29. Policy label preserved: version_mismatch. "
            "TV5 CSV's observed 3.846.485.202.609 is corrected to ...209.609 "
            "per the high-resolution crop."
        ),
        "locator_note": "Manual five-case evidence; TV5 observed value corrected by 7,000 VND.",
        "secondary_source_report_id": "GVR_2020H1_CONSOL_REVIEWED",
        "secondary_source_url": "https://static2.vietstock.vn/data/HOSE/2020/BCTC/VN/QUY%202/GVR_Baocaotaichinh_6T_2020_Soatxet_Hopnhat.pdf",
        "secondary_pdf_page": "9",
        "secondary_printed_page": "7",
        "secondary_line_code": "429",
        "secondary_line_label": "Lợi ích cổ đông không kiểm soát",
    },
    "TV5-100": {
        "observed_value": "-742147767068",
        "absolute_error": "0",
        "relative_error": "0",
        "pass": "TRUE",
        "error_class": "",
        "verification_status": "verified_derived_cross_report",
        "audit_method": "9m_original_minus_6m_reviewed",
        "locator_source": "tv1_five_case",
        "line_locator_basis": "human_five_case",
        "pdf_page": "11",
        "printed_page": "9",
        "line_code": "40",
        "line_label": "Lưu chuyển tiền thuần từ hoạt động tài chính",
        "evidence_note": (
            "GVR 2022Q3: 9M original PDF p11/in9 code 40 -1.258.636.758.976 - "
            "reviewed 6M2022 PDF p12/in10 code 40 -516.488.991.908 = "
            "-742.147.767.068, matching the locked value. Both PDFs predate "
            "as_of_date=2022-10-31. The original 6M2022 PDF p11/in9 code 40 "
            "-2.905.955.282.086 is a contrast source, not the locked base."
        ),
        "locator_note": "Manual five-case evidence; TV5's original FALSE was resolved by the annex.",
        "secondary_source_report_id": "GVR_2022Q2_CONSOL_REVIEWED",
        "secondary_source_url": "https://static2.vietstock.vn/data/HOSE/2022/BCTC/VN/QUY%202/GVR_Baocaotaoichinh_6T_2022_Soatxet_Hopnhat.pdf",
        "secondary_pdf_page": "12",
        "secondary_printed_page": "10",
        "secondary_line_code": "40",
        "secondary_line_label": "Lưu chuyển tiền thuần từ hoạt động tài chính",
    },
    "TV5-016": {
        "verification_status": "tv5_combined_evidence_pass",
        "audit_method": "equity_total_nci_zero_evidence",
        "locator_source": "tv5_independent_review",
        "line_locator_basis": "human_tv5_combined",
        "pdf_page": "6",
        "printed_page": "4",
        "line_code": "",
        "line_label": "Tổng vốn chủ sở hữu (ngân hàng)",
        "evidence_note": (
            "VIB 2025Q2 PDF p6/in4 total equity 43.627.741 million VND; p11/in9 "
            "note 1 says the only subsidiary VIB AMC is 100% owned; p13/in11 "
            "explains NCI is the part not owned by the bank. NCI is zero, so "
            "equity_parent equals total equity. Combined-evidence pass."
        ),
        "locator_note": (
            "TV5 combined evidence; supporting pages 11/in9 and 13/in11. The "
            "bank balance sheet prints the total-equity label without a "
            "separate numeric line code in the OCR row context."
        ),
        "secondary_pdf_page": "11",
        "secondary_printed_page": "9",
        "secondary_line_label": "Thuyết minh 1 - công ty con sở hữu 100%",
    },
    "TV5-035": {
        "verification_status": "verified_combined_evidence",
        "audit_method": "equity_total_nci_zero_evidence",
        "locator_source": "tv1_visual_plus_tv5",
        "line_locator_basis": "human_tv1_partial_plus_tv5",
        "pdf_page": "6",
        "printed_page": "3",
        "line_code": "400",
        "line_label": "Tổng vốn chủ sở hữu (ngân hàng)",
        "evidence_note": (
            "SSB 2026Q1 PDF p6/in3 total equity 41.481.767 million VND; p11/in8 "
            "note 1 says there is one subsidiary and ownership/voting rights are "
            "100%; p8/in5 shows the NCI line in the income statement as a dash. "
            "Combined-evidence pass; the balance sheet does not print a separate "
            "NCI line."
        ),
        "locator_note": (
            "TV5 combined evidence; supporting pages 11/in8 and 8/in5. TV1's "
            "partial row recorded line 400; OCR row context shows the bank "
            "section label 'Vốn chủ sở hữu' (VI), so 400 is retained only as "
            "TV1's partial locator, not as a confirmed bank-template code."
        ),
        "secondary_pdf_page": "11",
        "secondary_printed_page": "8",
        "secondary_line_label": "Thuyết minh 1 - công ty con sở hữu 100%",
    },
}

# Locator-only corrections. These never change the locked value, pass/fail
# result, or policy label; they only make the printed page/line evidence
# explicit where the generic TV5-note or OCR parser is ambiguous.
LOCATOR_OVERRIDES: dict[str, dict[str, str]] = {
    "TV5-007": {
        "pdf_page": "11",
        "printed_page": "8",
        "line_code": "400, 429",
        "line_label": "Vốn chủ sở hữu thuộc cổ đông công ty mẹ",
        "line_locator_basis": "ocr_row_context_code",
        "locator_note": (
            "OCR row context shows line 400 (equity) and line 429 (NCI); "
            "TV5 note provides page 11/in 8."
        ),
    },
    "TV5-011": {
        "pdf_page": "11",
        "printed_page": "7",
        "line_code": "",
        "line_label": "Tổng vốn chủ sở hữu (ngân hàng)",
        "line_locator_basis": "ocr_row_context_label",
        "locator_note": (
            "Bank balance-sheet row context shows 'Tổng vốn chủ sở hữu'; the "
            "numeric token 27 is a note reference, not a printed line code. "
            "The NCI line is not separately coded."
        ),
    },
    "TV5-014": {
        "pdf_page": "10",
        "printed_page": "7",
        "line_code": "",
        "line_label": "Tổng vốn chủ sở hữu (ngân hàng)",
        "line_locator_basis": "ocr_row_context_label",
        "locator_note": (
            "Bank balance-sheet row context shows 'Tổng vốn chủ sở hữu'; the "
            "numeric token 25 is a note reference, not a printed line code. "
            "The NCI line is not separately coded."
        ),
    },
    "TV5-032": {
        "pdf_page": "7",
        "printed_page": "4",
        "line_code": "",
        "line_label": "Tổng vốn chủ sở hữu (ngân hàng)",
        "line_locator_basis": "ocr_row_context_label",
        "locator_note": (
            "Bank balance-sheet row context shows 'Tổng vốn chủ sở hữu'; the "
            "numeric token 23 is a note reference, not a printed line code. "
            "The NCI line is not separately coded."
        ),
    },
    "TV5-037": {
        "pdf_page": "5",
        "printed_page": "2",
        "line_code": "VIII",
        "line_label": "Vốn và các quỹ (tổng VCSH)",
        "line_locator_basis": "ocr_row_context_code",
        "locator_note": (
            "OCR row context shows section VIII 'Vốn và các quỹ'; the NCI "
            "line is not separately coded."
        ),
    },
    "TV5-040": {
        "pdf_page": "7",
        "printed_page": "5",
        "line_code": "400 - 429",
        "line_label": "Vốn chủ sở hữu thuộc cổ đông công ty mẹ",
        "line_locator_basis": "expected_template",
        "locator_note": (
            "TV5 note gives page 7/in 5 and both values but no line code; the "
            "non-bank balance-sheet template maps equity_parent to 400 - 429. "
            "OCR identified only line 429 on the NCI row."
        ),
    },
    "TV5-051": {
        "pdf_page": "5",
        "printed_page": "2",
        "line_code": "VII",
        "line_label": "Vốn và các quỹ (tổng VCSH)",
        "line_locator_basis": "ocr_row_context_code",
        "locator_note": (
            "OCR row context shows section VII 'Vốn và các quỹ'; numeric "
            "tokens 13 and 11 are note/column references, not line codes. "
            "The NCI line is not separately coded."
        ),
    },
    "TV5-061": {
        "pdf_page": "9",
        "printed_page": "5",
        "line_code": "400, 429",
        "line_label": "Vốn chủ sở hữu - Lợi ích cổ đông không kiểm soát",
        "line_locator_basis": "tv5_note_code",
        "locator_note": "TV5 note explicitly says dòng 400 trừ 429.",
    },
    "TV5-067": {
        "pdf_page": "8",
        "printed_page": "6",
        "line_code": "VIII",
        "line_label": "Vốn và các quỹ (tổng VCSH)",
        "line_locator_basis": "ocr_row_context_code",
        "locator_note": (
            "OCR row context shows section VIII 'Vốn và các quỹ'; the NCI "
            "line is not separately coded."
        ),
    },
    "TV5-073": {
        "pdf_page": "6",
        "printed_page": "5",
        "line_code": "400, 429",
        "line_label": "Vốn chủ sở hữu - Lợi ích cổ đông không kiểm soát",
        "line_locator_basis": "tv5_note_code",
        "locator_note": "TV5 note explicitly says dòng 400 trừ 429.",
    },
    "TV5-079": {
        "pdf_page": "5",
        "printed_page": "3",
        "line_code": "VIII",
        "line_label": "Tổng thu nhập hoạt động (I–VII)",
        "line_locator_basis": "derived_components",
        "locator_note": (
            "TV5 note sums components I–VII; the total line is VIII, but the "
            "note does not print its code."
        ),
    },
    "TV5-087": {
        "pdf_page": "3",
        "printed_page": "2",
        "line_code": "VIII, IX",
        "line_label": "Vốn và các quỹ; lợi ích cổ đông thiểu số (trống)",
        "line_locator_basis": "tv5_note_code",
        "locator_note": (
            "TV5 note explicitly gives dòng VIII and dòng IX; line IX is blank, "
            "so equity_parent equals total equity."
        ),
    },
}

ITEM_LABELS_VI = {
    "equity_parent": "Vốn chủ sở hữu thuộc cổ đông công ty mẹ",
    "equity_total": "Vốn chủ sở hữu",
    "nci": "Lợi ích cổ đông không kiểm soát",
    "total_assets": "Tổng tài sản",
    "total_liabilities": "Nợ phải trả",
    "net_revenue": "Doanh thu thuần",
    "gross_profit": "Lợi nhuận gộp",
    "net_income_total": "Lợi nhuận sau thuế",
    "net_income_parent": "Lợi nhuận sau thuế thuộc cổ đông công ty mẹ",
    "operating_cash_flow": "Lưu chuyển tiền thuần từ hoạt động kinh doanh",
    "investing_cash_flow": "Lưu chuyển tiền thuần từ hoạt động đầu tư",
    "financing_cash_flow": "Lưu chuyển tiền thuần từ hoạt động tài chính",
    "bank_interest_income": "Thu nhập lãi và các khoản tương tự",
    "net_interest_income": "Thu nhập lãi thuần",
    "total_operating_income": "Tổng thu nhập hoạt động",
}

EXPECTED_CODES: dict[str, list[str]] = {
    "equity_parent": ["400", "429"],
    "equity_total": ["400", "VIII", "VII", "V"],
    "nci": ["429"],
    "total_assets": ["270"],
    "total_liabilities": ["300"],
    "net_revenue": ["10"],
    "gross_profit": ["20"],
    "net_income_total": ["60"],
    "net_income_parent": ["61"],
    "operating_cash_flow": ["20", "I"],
    "investing_cash_flow": ["30", "II"],
    "financing_cash_flow": ["40", "III"],
    "bank_interest_income": ["I", "1"],
    "net_interest_income": ["I", "II", "1", "2"],
    "total_operating_income": ["VIII", "VII", "Tổng thu nhập hoạt động", "TỔNG THU NHẬP HOẠT ĐỘNG"],
}

PAGE_RE = re.compile(r"\btrang\s*(\d+)", re.IGNORECASE)
PRINTED_RE = re.compile(r"(?:\(\s*(?:trang\s+)?in\s*(\d+)\s*\)|/\s*in\s*(\d+))", re.IGNORECASE)
LINE_NUM_RE = re.compile(
    r"(?:d\u00f2ng|m\u00e3|code|m\u1ee5c)\s*([0-9IVX]+(?:[.,]\s*[0-9IVX]+)*)",
    re.IGNORECASE,
)
LINE_LABEL_RE = re.compile(
    r"(?:d\u00f2ng|m\u00e3|code|m\u1ee5c)\s+([^\d,;:()]{3,80})",
    re.IGNORECASE,
)
LEADING_CODE_RE = re.compile(r"^(\d{2,3}[a-zA-Z]?|[IVX]{1,4})(?:\b|[.\s])")
VALUE_TOKEN_RE = re.compile(r"^\(?-?[\d.,]{4,}\)?$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def decimal(value: str) -> Decimal:
    return Decimal(str(value).strip())


def format_relative_error(observed: str, expected: str) -> str:
    obs = decimal(observed)
    exp = decimal(expected)
    if exp == 0:
        return "0" if obs == 0 else "inf"
    relative = abs(obs - exp) / abs(exp)
    if relative == 0:
        return "0"
    return format(relative, ".12g")


def normalize_context(raw_context: Any) -> list[str]:
    if isinstance(raw_context, dict):
        raw_context = raw_context.get("row_context", [])
    if not isinstance(raw_context, list):
        return []
    tokens = [str(token).strip() for token in raw_context if str(token).strip()]
    if len(tokens) > 3 and all(len(token) <= 2 for token in tokens):
        return ["".join(tokens)]
    return tokens


def token_is_value(token: str) -> bool:
    if not VALUE_TOKEN_RE.match(token):
        return False
    digits = re.sub(r"\D", "", token)
    return len(digits) >= 4


def score_code(token: str, item_code: str) -> int:
    token = token.strip()
    expected = EXPECTED_CODES.get(item_code, [])
    score = 0
    if token in expected:
        score += 100
    if re.fullmatch(r"[IVX]{1,4}", token):
        score += 25
    elif re.fullmatch(r"\d{3}[a-zA-Z]?", token):
        score += 20
    elif re.fullmatch(r"\d{2}[a-zA-Z]?", token):
        score += 10
    elif re.fullmatch(r"\d[a-zA-Z]?", token):
        score += 5
    if re.fullmatch(r"\d{4}", token):
        score -= 50
    return score


def extract_leading_code(token: str) -> str:
    token = token.strip()
    # OCR often merges a line code with the following section letter
    # (e.g. "400D.VON CHU SO HUU").
    token = re.sub(r"^(\d{3})[A-Z](?=[.\s])", r"\1", token)
    match = LEADING_CODE_RE.match(token)
    if match:
        return match.group(1)
    # OCR may also merge the code with the label (e.g. "VIIV6n...").
    match = re.match(r"^(\d{3})(?=[A-Za-zÀ-ỹ])", token)
    if match:
        return match.group(1)
    match = re.match(r"^([IVX]{1,4})(?=[A-Za-zÀ-ỹ])", token)
    if match:
        return match.group(1)
    return ""


def choose_code(tokens: Iterable[str], item_code: str) -> str:
    """Return a code only when it matches the item's printed-code template.

    OCR row contexts contain note references and column numbers that look like
    line codes (for example 23, 25, 27). Accepting only known template codes
    keeps those out of the locator ledger.
    """
    expected = EXPECTED_CODES.get(item_code, [])
    candidates: list[str] = []
    for token in tokens:
        code = extract_leading_code(token)
        if code and code not in candidates:
            candidates.append(code)
    accepted = [code for code in candidates if code in expected]
    if not accepted:
        return ""
    return max(accepted, key=lambda code: score_code(code, item_code))


def extract_ocr_code(context: list[str], item_code: str) -> str:
    """Return a printed line code from an OCR row context, if one is reliable."""
    if not context:
        return ""
    first_value = len(context)
    for index, token in enumerate(context):
        if token_is_value(token):
            first_value = index
            break
    return choose_code(context[:first_value], item_code)


def parse_page(note: str) -> tuple[str, str]:
    pages = list(PAGE_RE.finditer(note))
    if not pages:
        return "", ""
    first = pages[0]
    page = first.group(1)
    tail = note[first.end() : first.end() + 40]
    printed_match = PRINTED_RE.search(tail)
    printed = ""
    if printed_match:
        printed = printed_match.group(1) or printed_match.group(2) or ""
    return page, printed


def parse_second_page(note: str) -> tuple[str, str]:
    pages = list(PAGE_RE.finditer(note))
    if len(pages) < 2:
        return "", ""
    second = pages[1]
    page = second.group(1)
    tail = note[second.end() : second.end() + 40]
    printed_match = PRINTED_RE.search(tail)
    printed = ""
    if printed_match:
        printed = printed_match.group(1) or printed_match.group(2) or ""
    return page, printed


def clean_line_label(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip(" .,:;-")
    for separator in (" cột ", ", cột ", ";", " — ", " - "):
        if separator in text:
            text = text.split(separator, 1)[0].strip(" .,:;-")
    return text


def normalize_label(label: str, item_code: str) -> str:
    label = clean_line_label(label)
    standard = ITEM_LABELS_VI.get(item_code, "")
    if not label:
        return standard
    if label.casefold() == standard.casefold():
        return standard
    if label.isupper() and standard:
        return standard
    return label


def status_for_basis(basis: str) -> str:
    if basis in {
        "human_base",
        "human_five_case",
    }:
        return "verified"
    if basis == "human_tv1_partial_plus_tv5":
        return "partial"
    if basis in {
        "human_tv5_combined",
        "tv5_note_code",
        "tv5_note_label",
    }:
        return "reported"
    if basis in {
        "ocr_row_context_code",
        "ocr_row_context_label",
        "expected_template",
        "derived_components",
        "item_label_only",
    }:
        return "candidate"
    return ""


def parse_tv5_line(note: str, item_code: str) -> tuple[str, str, str]:
    """Return (line_code, line_label, basis) from a TV5 evidence note.

    A code is accepted only when the note uses an explicit locator keyword
    (dòng/mã/code/mục). This avoids treating note numbers and column numbers
    as line codes.
    """
    codes: list[str] = []
    for match in LINE_NUM_RE.finditer(note):
        raw = match.group(1).replace(" ", "")
        for part in re.split(r"[,.]\s*", raw):
            part = part.strip()
            if part and part not in codes:
                codes.append(part)
    if codes:
        if item_code == "equity_parent":
            if "400" in note and "429" in note:
                return "400, 429", "", "tv5_note_code"
            bank_codes = [code for code in codes if code in ("VII", "VIII", "IX")]
            if len(bank_codes) >= 2:
                return ", ".join(bank_codes), "", "tv5_note_code"
        best = max(codes, key=lambda code: score_code(code, item_code))
        return best, "", "tv5_note_code"
    label_match = LINE_LABEL_RE.search(note)
    if label_match:
        label = clean_line_label(label_match.group(1))
        if label:
            return "", label, "tv5_note_label"
    return "", "", ""


def extract_ocr_locator(
    ocr_entry: dict[str, Any] | None,
    item_code: str,
    expected_value: str,
    page_hint: str,
) -> tuple[str, str, str, str]:
    """Return (page, printed_page, line_code, basis) from OCR row contexts."""
    if not ocr_entry:
        return "", "", "", ""
    target_items = [item_code]
    if item_code == "equity_parent":
        target_items = ["equity_total", "nci"]
    codes: list[str] = []
    page = ""
    printed = ""
    for pdf in ocr_entry.get("pdfs", []):
        for target in pdf.get("targets", []):
            if target.get("item_code") not in target_items:
                continue
            candidates = target.get("candidates", [])
            if not candidates:
                continue
            matching = [
                candidate
                for candidate in candidates
                if str(candidate.get("match", {}).get("token", "")).replace(".", "")
                == str(expected_value).replace(".", "")
            ]
            pool = matching or candidates
            if page_hint:
                same_page = [
                    candidate
                    for candidate in pool
                    if str(candidate.get("pdf_page_number")) == str(page_hint)
                ]
                if same_page:
                    pool = same_page
            candidate = max(
                pool,
                key=lambda item: float(
                    item.get("row_context", {}).get("ocr_confidence", 0) or 0
                ),
            )
            context = normalize_context(candidate.get("row_context", {}))
            code = extract_ocr_code(context, item_code)
            if code and code not in codes:
                codes.append(code)
            if not page:
                page = str(candidate.get("pdf_page_number") or "")
                printed = str(candidate.get("printed_page_number") or "")
    if item_code == "equity_parent" and "400" in codes and "429" in codes:
        return page, printed, "400, 429", "ocr_row_context_code"
    if codes:
        return page, printed, codes[0], "ocr_row_context_code"
    return page, printed, "", ""


def secondary_from_note(note: str) -> tuple[str, str]:
    if not any(
        marker in note
        for marker in (
            "6T - Q1",
            "6M - Q1",
            "FY - 9M",
            "cả năm - 9M",
            "12M - 9M",
            "9M - 6M",
            "Q4",
        )
    ):
        return "", ""
    return parse_second_page(note)


def infer_audit_method(note: str, item_code: str, value_type: str) -> str:
    if value_type == "derived":
        return "equity_total_minus_nci"
    if any(marker in note for marker in ("6T - Q1", "6M - Q1")):
        return "ytd_minus_q1"
    if any(marker in note for marker in ("FY - 9M", "cả năm - 9M", "12M - 9M")):
        return "fy_minus_9m"
    if "9M - 6M" in note:
        return "9m_minus_6m"
    if "Q4" in note and "9M" in note:
        return "fy_minus_9m"
    if item_code == "total_operating_income" and "I " in note:
        return "sum_is_components"
    return "direct_pdf"


def build_row(
    locked_row: dict[str, Any],
    base_row: dict[str, str],
    tv5_row: dict[str, str],
    ocr_entry: dict[str, Any] | None,
    pdf_hash_ok: bool,
) -> dict[str, str]:
    sample_id = base_row["sample_id"]
    note = tv5_row["evidence_note"]
    expected_value = base_row["expected_value"]
    observed_value = tv5_row["observed_value"]
    pass_value = tv5_row["pass"]
    error_class = tv5_row["error_class"]
    verification_status = tv5_row["error_class"] or "tv5_reported"
    audit_method = infer_audit_method(note, base_row["item_code"], base_row["value_type"])
    locator_source = "tv5_independent_review"
    line_locator_basis = ""
    page, printed = parse_page(note)
    line_code, line_label, line_basis = parse_tv5_line(note, base_row["item_code"])
    if line_basis:
        line_locator_basis = line_basis
    if line_label:
        line_label = normalize_label(line_label, base_row["item_code"])
    secondary_report_id = ""
    secondary_url = ""
    secondary_page = ""
    secondary_printed = ""
    secondary_line = ""
    secondary_line_label = ""
    locator_note = ""

    # Verified TV1 rows keep their existing page/line values.
    if base_row["verification_status"] in {
        "verified_direct",
        "verified_derived",
        "verified_derived_cross_report",
    } and sample_id not in CASE_OVERRIDES:
        page = base_row["pdf_page"]
        printed = base_row["printed_page"]
        line_code = base_row["line_code"]
        line_label = ITEM_LABELS_VI.get(
            base_row["item_code"], base_row["line_label"]
        )
        line_locator_basis = "human_base"
        locator_source = "tv1_human_verified"
        verification_status = base_row["verification_status"]
        audit_method = base_row["audit_method"]
        locator_note = "TV1 visual verification from the 2026-12-06 locked-rebuild ledger."

    # OCR fallback only when TV5 did not provide a line reference, or when the
    # page is missing. A TV5 note label is human evidence and is never replaced
    # by OCR text.
    if sample_id not in CASE_OVERRIDES and (
        (not line_code and not line_label) or not page
    ):
        ocr_page, ocr_printed, ocr_code, ocr_basis = extract_ocr_locator(
            ocr_entry,
            base_row["item_code"],
            expected_value,
            page,
        )
        if not page and ocr_page:
            page = ocr_page
        if not printed and ocr_printed:
            printed = ocr_printed
        if not line_code and ocr_code:
            if base_row["item_code"] == "equity_parent" and ocr_code in ("400", "429"):
                line_code = "400 - 429"
                line_locator_basis = "expected_template"
                locator_note = (
                    "Page from TV5 evidence; OCR identified only one of lines "
                    "400/429, so the pair is the balance-sheet template expectation."
                )
            else:
                line_code = ocr_code
                line_locator_basis = ocr_basis
                locator_note = "Page from TV5 evidence; line code from OCR row context."
            line_label = ITEM_LABELS_VI.get(base_row["item_code"], line_label)

    # Template fallback only when neither a code nor a label is available.
    if not line_code and not line_label:
        expected_locator = base_row.get("line_code_expected", "").strip()
        if base_row["item_code"] == "equity_parent" and base_row["entity_group"] == "bank":
            line_label = "Tổng vốn chủ sở hữu (ngân hàng)"
            line_locator_basis = "item_label_only"
            locator_note = (
                "Bank balance sheet; printed line code not captured. "
                "Use the page and item label as the locator."
            )
        elif expected_locator:
            line_code = expected_locator
            line_label = ITEM_LABELS_VI.get(base_row["item_code"], "")
            line_locator_basis = "expected_template"
            locator_note = (
                "Line code is the balance-sheet/income-statement template "
                "expectation, not a verified printed code."
            )
        else:
            line_label = ITEM_LABELS_VI.get(base_row["item_code"], "")
            line_locator_basis = "item_label_only"
            locator_note = (
                "Page is TV5-reported; no printed line code was captured. "
                "The item label is used as the locator."
            )

    # Secondary page for cross-period derivations.
    if not secondary_page and sample_id not in CASE_OVERRIDES:
        secondary_page, secondary_printed = secondary_from_note(note)
        if secondary_page:
            secondary_line = line_code
            secondary_line_label = line_label or ITEM_LABELS_VI.get(
                base_row["item_code"], ""
            )
            locator_note = (locator_note + " " if locator_note else "") + (
                "Secondary page is the prior-period input named in the TV5 note."
            )

    # Apply manual five-case and combined-evidence overrides last.
    if sample_id in CASE_OVERRIDES:
        override = CASE_OVERRIDES[sample_id]
        page = override.get("pdf_page", page)
        printed = override.get("printed_page", printed)
        line_code = override.get("line_code", line_code)
        line_label = override.get("line_label", line_label)
        line_locator_basis = override.get("line_locator_basis", line_locator_basis)
        locator_source = override.get("locator_source", locator_source)
        verification_status = override.get("verification_status", verification_status)
        audit_method = override.get("audit_method", audit_method)
        observed_value = override.get("observed_value", observed_value)
        pass_value = override.get("pass", pass_value)
        error_class = override.get("error_class", error_class)
        note = override.get("evidence_note", note)
        locator_note = override.get("locator_note", locator_note)
        secondary_report_id = override.get("secondary_source_report_id", secondary_report_id)
        secondary_url = override.get("secondary_source_url", secondary_url)
        secondary_page = override.get("secondary_pdf_page", secondary_page)
        secondary_printed = override.get("secondary_printed_page", secondary_printed)
        secondary_line = override.get("secondary_line_code", secondary_line)
        secondary_line_label = override.get("secondary_line_label", secondary_line_label)

    # Locator-only corrections are applied last so they cannot alter values,
    # pass/fail results, policy labels, or date fields.
    if sample_id in LOCATOR_OVERRIDES:
        locator_override = LOCATOR_OVERRIDES[sample_id]
        page = locator_override.get("pdf_page", page)
        printed = locator_override.get("printed_page", printed)
        line_code = locator_override.get("line_code", line_code)
        line_label = locator_override.get("line_label", line_label)
        line_locator_basis = locator_override.get(
            "line_locator_basis", line_locator_basis
        )
        locator_note = locator_override.get("locator_note", locator_note)

    absolute_error = tv5_row["absolute_error"]
    relative_error = tv5_row["relative_error"]
    if sample_id in CASE_OVERRIDES:
        override = CASE_OVERRIDES[sample_id]
        absolute_error = override.get(
            "absolute_error",
            str(abs(decimal(observed_value) - decimal(expected_value))),
        )
        relative_error = override.get(
            "relative_error",
            format_relative_error(observed_value, expected_value),
        )
    elif pass_value != "TRUE":
        absolute_error = str(abs(decimal(observed_value) - decimal(expected_value)))
        relative_error = format_relative_error(observed_value, expected_value)

    if verification_status in ("", "traceability_missing"):
        verification_status = "tv5_reported"

    if pass_value == "TRUE" and verification_status == "tv5_reported":
        verification_status = (
            "tv5_reported_derived" if audit_method != "direct_pdf" else "tv5_reported_direct"
        )

    if not line_label:
        line_label = ITEM_LABELS_VI.get(base_row["item_code"], "")
    line_locator_status = status_for_basis(line_locator_basis)

    if not pdf_hash_ok:
        locator_note = (locator_note + " " if locator_note else "") + "PDF hash mismatch."

    return {
        "sample_id": sample_id,
        "fact_id": base_row["fact_id"],
        "ticker": base_row["ticker"],
        "entity_group": base_row["entity_group"],
        "statement_type": base_row["statement_type"],
        "item_code": base_row["item_code"],
        "fiscal_period": base_row["fiscal_period"],
        "period_type": base_row["period_type"],
        "value_type": base_row["value_type"],
        "expected_value": expected_value,
        "observed_value": observed_value,
        "unit": base_row["unit"],
        "source_report_id": base_row["source_report_id"],
        "source_ref": base_row["source_ref"],
        "derived_from": base_row["derived_from"],
        "absolute_error": absolute_error,
        "relative_error": relative_error,
        "pass": pass_value,
        "error_class": error_class,
        "auditor": (
            "TV1-Chi"
            if locator_source == "tv1_human_verified"
            else "TV1-Chi + TV5-Linh"
            if locator_source in ("tv1_five_case", "tv1_visual_plus_tv5")
            else "TV5-Linh"
        ),
        "evidence_note": note,
        "checked_at": (
            base_row["checked_at"]
            if locator_source == "tv1_human_verified" and base_row["checked_at"]
            else TV5_CHECKED_AT
            if locator_source == "tv5_independent_review"
            else "2026-12-07"
        ),
        "verification_status": verification_status,
        "audit_method": audit_method,
        "locator_source": locator_source,
        "line_locator_basis": line_locator_basis,
        "line_locator_status": line_locator_status,
        "pdf_page": page,
        "printed_page": printed,
        "line_code": line_code,
        "line_label": line_label,
        "secondary_source_report_id": secondary_report_id,
        "secondary_source_url": secondary_url,
        "secondary_pdf_page": secondary_page,
        "secondary_printed_page": secondary_printed,
        "secondary_line_code": secondary_line,
        "secondary_line_label": secondary_line_label,
        "pdf_path_workspace": base_row["pdf_path_workspace"],
        "pdf_sha256": base_row["pdf_sha256"],
        "source_url": base_row["source_url"],
        "as_of_date": base_row["as_of_date"],
        "report_date": base_row["report_date"],
        "date_delta_days": base_row["date_delta_days"],
        "date_status": base_row["date_status"],
        "pit_cutoff_conservative": base_row["pit_cutoff_conservative"],
        "line_code_expected": base_row["line_code_expected"],
        "locator_note": locator_note,
        "reconciled_at": RECONCILED_AT,
    }


def validate_sources() -> tuple[
    list[dict[str, Any]],
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
    dict[str, Any],
]:
    locked_document = json.loads(LOCKED_SAMPLE.read_text(encoding="utf-8"))
    locked_rows = locked_document["rows"]
    base_rows = read_csv(BASE_LEDGER)
    tv5_rows = read_csv(TV5_AUDIT)
    five_case_rows = read_csv(FIVE_CASE_EVIDENCE)
    ocr_document = json.loads(OCR_CANDIDATES.read_text(encoding="utf-8"))

    if sha256_file(LOCKED_SAMPLE) != LOCKED_SHA256:
        raise SystemExit(f"Locked sample hash mismatch: {LOCKED_SAMPLE}")
    if len(locked_rows) != 100 or len(base_rows) != 100 or len(tv5_rows) != 100:
        raise SystemExit("Expected exactly 100 rows in locked sample, base ledger, and TV5 audit.")

    for index, (locked, base, tv5) in enumerate(zip(locked_rows, base_rows, tv5_rows), start=1):
        if not (locked["fact_id"] == base["fact_id"] == tv5["fact_id"]):
            raise SystemExit(f"fact_id/order mismatch at row {index}: {locked['fact_id']} / {base['fact_id']} / {tv5['fact_id']}")
        if decimal(locked["value"]) != decimal(base["expected_value"]):
            raise SystemExit(f"Locked value differs from base expected_value at row {index}")
        if decimal(base["expected_value"]) != decimal(tv5["expected_value"]):
            raise SystemExit(f"TV5 expected_value differs from base at row {index}")

    if sha256_file(SNAPSHOT_LONG) != SNAPSHOT_SHA256:
        raise SystemExit("Snapshot long CSV hash mismatch.")
    if sha256_file(SNAPSHOT_RAW) != RAW_SNAPSHOT_SHA256:
        raise SystemExit("Snapshot raw CSV hash mismatch.")
    if lf_sha256(PHASE1_ARCHIVE) != PHASE1_ARCHIVE_LF_SHA256:
        raise SystemExit("phase1_pdf_archive_v0.3.csv LF hash mismatch.")

    return locked_rows, base_rows, tv5_rows, five_case_rows, ocr_document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate inputs and print the summary without writing outputs")
    parser.add_argument("--write", action="store_true", help="write the private detail package and public aggregate summary")
    parser.add_argument("--skip-pdf-hash", action="store_true", help="skip re-hashing the 100 source PDFs")
    args = parser.parse_args()
    if not args.check and not args.write:
        args.check = True

    locked_rows, base_rows, tv5_rows, five_case_rows, ocr_document = validate_sources()
    ocr_by_fid = {entry["sample_fact_id"]: entry for entry in ocr_document["rows"]}

    pdf_hash_checked = 0
    pdf_hash_failures: list[str] = []
    if not args.skip_pdf_hash:
        for base_row in base_rows:
            pdf_path = ROOT / base_row["pdf_path_workspace"]
            if not pdf_path.exists() or sha256_file(pdf_path) != base_row["pdf_sha256"]:
                pdf_hash_failures.append(
                    f"{base_row['sample_id']} {base_row['pdf_path_workspace']}"
                )
            else:
                pdf_hash_checked += 1
    if pdf_hash_failures:
        raise SystemExit(
            "PDF hash mismatch for " + str(len(pdf_hash_failures)) + " file(s): "
            + "; ".join(pdf_hash_failures)
        )

    rows = [
        build_row(
            locked_row,
            base_row,
            tv5_row,
            ocr_by_fid.get(base_row["fact_id"]),
            pdf_hash_ok=True,
        )
        for locked_row, base_row, tv5_row in zip(locked_rows, base_rows, tv5_rows)
    ]

    # Structural checks.
    missing_page = [row["sample_id"] for row in rows if not row["pdf_page"]]
    missing_line = [
        row["sample_id"]
        for row in rows
        if not row["line_code"] and not row["line_label"]
    ]
    if missing_page or missing_line:
        raise SystemExit(f"Missing locators: pages={missing_page}, lines={missing_line}")

    pass_counts = Counter(row["pass"] for row in rows)
    error_counts = Counter(row["error_class"] for row in rows if row["error_class"])
    status_counts = Counter(row["verification_status"] for row in rows)
    source_counts = Counter(row["locator_source"] for row in rows)
    basis_counts = Counter(row["line_locator_basis"] for row in rows)
    line_status_counts = Counter(row["line_locator_status"] for row in rows)
    coded_line_locators = sum(1 for row in rows if row["line_code"])
    label_only_line_locators = sum(
        1 for row in rows if not row["line_code"] and row["line_label"]
    )
    numeric_line_codes = sum(
        1 for row in rows if row["line_code"] and re.search(r"\d", row["line_code"])
    )
    roman_line_codes = sum(
        1 for row in rows if row["line_code"] and not re.search(r"\d", row["line_code"])
    )
    printed_pages = sum(1 for row in rows if row["printed_page"])
    if coded_line_locators + label_only_line_locators != 100:
        raise SystemExit(
            "Unexpected line locator split: "
            f"{coded_line_locators} coded + {label_only_line_locators} label-only"
        )
    if set(line_status_counts) - {"verified", "partial", "reported", "candidate"}:
        raise SystemExit(f"Unexpected line locator status: {dict(line_status_counts)}")
    expected_line_status = {
        "verified": 17,
        "partial": 1,
        "reported": 62,
        "candidate": 20,
    }
    if dict(line_status_counts) != expected_line_status:
        raise SystemExit(
            "Unexpected line status split: "
            f"{dict(line_status_counts)} != {expected_line_status}"
        )

    policy_c = {
        "BID-049": next(row for row in rows if row["sample_id"] == "TV5-049"),
        "GVR-095": next(row for row in rows if row["sample_id"] == "TV5-095"),
        "GAS-054": next(row for row in rows if row["sample_id"] == "TV5-054"),
    }
    for sample_id, row in policy_c.items():
        expected_label = "source_unverified" if sample_id == "GAS-054" else "version_mismatch"
        if row["error_class"] != expected_label:
            raise SystemExit(f"Policy C label mismatch for {sample_id}: {row['error_class']} != {expected_label}")

    if pass_counts.get("TRUE") != 96 or pass_counts.get("FALSE") != 4:
        raise SystemExit(f"Unexpected pass counts: {dict(pass_counts)}")
    if source_counts.get("tv1_human_verified") != 12:
        raise SystemExit(f"Unexpected TV1 human-verified count: {dict(source_counts)}")
    if source_counts.get("tv1_visual_plus_tv5") != 1:
        raise SystemExit(f"Unexpected TV1 combined-evidence count: {dict(source_counts)}")
    if source_counts.get("tv1_five_case") != 5:
        raise SystemExit(f"Unexpected five-case count: {dict(source_counts)}")
    if source_counts.get("tv5_independent_review") != 82:
        raise SystemExit(f"Unexpected TV5-only count: {dict(source_counts)}")

    summary = {
        "artifact": "tv1-locator-reconciliation",
        "version": "v0.1",
        "generated_at": RECONCILED_AT,
        "scope": "TV1 week 4 support for the TV5 100-value stratified audit; additive reconciliation only.",
        "locked_sample": {
            "path": LOCKED_SAMPLE.relative_to(ROOT).as_posix(),
            "sha256": LOCKED_SHA256,
            "rows": 100,
        },
        "protected_hashes": {
            "snapshot_long_csv": SNAPSHOT_SHA256,
            "snapshot_raw_csv": RAW_SNAPSHOT_SHA256,
            "phase1_pdf_archive_v0.3_lf_sha256": PHASE1_ARCHIVE_LF_SHA256,
        },
        "sources": {
            "base_ledger": {
                "path": BASE_LEDGER.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(BASE_LEDGER),
            },
            "tv5_audit": {
                "path": TV5_AUDIT.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(TV5_AUDIT),
            },
            "five_case_evidence": {
                "path": FIVE_CASE_EVIDENCE.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(FIVE_CASE_EVIDENCE),
            },
            "ocr_candidates": {
                "path": OCR_CANDIDATES.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(OCR_CANDIDATES),
            },
        },
        "summary": {
            "rows": len(rows),
            "fact_id_order_matches_locked": True,
            "expected_values_match_locked": True,
            "pdf_files_present_and_hashed": pdf_hash_checked,
            "page_locators": 100 - len(missing_page),
            "printed_page_locators": printed_pages,
            "line_locators": 100 - len(missing_line),
            "coded_line_locators": coded_line_locators,
            "label_only_line_locators": label_only_line_locators,
            "numeric_line_codes": numeric_line_codes,
            "roman_line_codes": roman_line_codes,
            "line_locator_status_counts": dict(line_status_counts),
            "verified_line_locators": line_status_counts.get("verified", 0),
            "partial_line_locators": line_status_counts.get("partial", 0),
            "reported_line_locators": line_status_counts.get("reported", 0),
            "candidate_line_locators": line_status_counts.get("candidate", 0),
            "locator_source_counts": dict(source_counts),
            "line_locator_basis_counts": dict(basis_counts),
            "verification_status_counts": dict(status_counts),
            "pass_true": pass_counts.get("TRUE", 0),
            "pass_false": pass_counts.get("FALSE", 0),
            "error_class_counts": dict(error_counts),
            "tv5_original_pass_true": sum(1 for row in tv5_rows if row["pass"] == "TRUE"),
            "tv5_original_pass_false": sum(1 for row in tv5_rows if row["pass"] == "FALSE"),
            "reconciled_pass_true": pass_counts.get("TRUE", 0),
            "reconciled_pass_false": pass_counts.get("FALSE", 0),
            "tv1_visual_verified_rows": 12,
            "tv1_combined_evidence_rows": 1,
            "tv1_five_case_rows": 5,
            "tv5_only_reported_rows": 82,
        },
        "policy_c": {
            "BID-049": {
                "fact_id": policy_c["BID-049"]["fact_id"],
                "label": policy_c["BID-049"]["error_class"],
            },
            "GVR-095": {
                "fact_id": policy_c["GVR-095"]["fact_id"],
                "label": policy_c["GVR-095"]["error_class"],
            },
            "GAS-054": {
                "fact_id": policy_c["GAS-054"]["fact_id"],
                "label": policy_c["GAS-054"]["error_class"],
            },
        },
        "additional_flag": {
            "POW-024": {
                "fact_id": next(row for row in rows if row["sample_id"] == "TV5-024")["fact_id"],
                "label": "vendor_1_dong",
                "note": "One-VND vendor difference in VCI bsa210; disclosed, not a policy C label.",
            }
        },
        "limitations": [
            "TV1 visual verification remains 12/100 plus 1 partial; 82 rows rely on TV5's independent PDF review, not a second TV1 visual pass.",
            "The base package's 12 verified / 1 partial / 87 pending statistics are preserved; this reconciliation is additive and does not rewrite that package.",
            "Printed page is absent in some PDFs; pdf_page is recorded for all 100 rows.",
            "Line locators are recorded as printed codes or line labels. TV5 notes with an explicit code/label are reported; OCR-derived codes, template expectations, and item-label-only locators are candidates and are marked in line_locator_basis and line_locator_status.",
            "No change was made to the locked sample, Snapshot v1.0, the five-case annex, the GAS Q1 trace, or phase1_pdf_archive_v0.3.csv.",
            "TV5's original CSV had 95 TRUE / 5 FALSE. The reconciled 96 TRUE / 4 FALSE reflects the five-case annex resolution of TV5-100 and the corrected TV5-095 NCI value; it does not modify TV5's delivered CSV.",
        ],
        "reproduction": {
            "command": "python scripts/reconcile_tv5_locator_support.py --write",
            "detail_csv": "runs/tv5-audit/locator-reconciliation-20261213/locator-reconciliation-100.csv",
            "detail_json": "runs/tv5-audit/locator-reconciliation-20261213/locator-reconciliation-100.json",
        },
    }

    print(json.dumps(summary["summary"], ensure_ascii=False, indent=2))
    print("policy C:", json.dumps(summary["policy_c"], ensure_ascii=False))
    print("basis:", json.dumps(dict(basis_counts), ensure_ascii=False))
    print("line status:", json.dumps(dict(line_status_counts), ensure_ascii=False))
    print("status:", json.dumps(dict(status_counts), ensure_ascii=False))

    if not args.write:
        print("CHECK OK (no files written)")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    detail_csv = OUT_DIR / "locator-reconciliation-100.csv"
    detail_json = OUT_DIR / "locator-reconciliation-100.json"
    readme_path = OUT_DIR / "README.md"
    checksums_path = OUT_DIR / "SHA256SUMS.txt"

    with detail_csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=TEMPLATE_FIELDS + EXTRA_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    detail_payload = {
        "artifact": "tv1-locator-reconciliation-detail",
        "version": "v0.1",
        "generated_at": RECONCILED_AT,
        "summary": summary["summary"],
        "policy_c": summary["policy_c"],
        "limitations": summary["limitations"],
        "rows": rows,
    }
    detail_json.write_text(json.dumps(detail_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    readme_path.write_text(
        "# TV1 — 100-sample locator reconciliation (2026-12-13)\n\n"
        "This folder is the private detail package for the TV1 week 4 locator support. "
        "It reconciles the locked 100-row sample with TV5's independent PDF review and "
        "the five-case annex. It does not modify the locked sample, Snapshot v1.0, the "
        "five-case annex, the GAS Q1 trace, or the Phase 1 PDF archive manifest.\n\n"
        "## Files\n\n"
        "- `locator-reconciliation-100.csv`: 100 rows, first 22 columns matching the audit template, plus locator/provenance columns.\n"
        "- `locator-reconciliation-100.json`: same rows plus summary metadata.\n"
        "- `SHA256SUMS.txt`: hashes for this package.\n\n"
        "## Result\n\n"
        f"- 100/100 rows have a PDF page locator; {printed_pages}/100 also have a printed page.\n"
        f"- 100/100 rows have a line locator: {coded_line_locators} with a printed code "
        f"(numeric or Roman), {label_only_line_locators} with a line label only.\n"
        f"- Line locator evidence status: {line_status_counts.get('verified', 0)} verified, "
        f"{line_status_counts.get('partial', 0)} partial, "
        f"{line_status_counts.get('reported', 0)} TV5-reported, "
        f"{line_status_counts.get('candidate', 0)} candidate (OCR/template).\n"
        f"- {pass_counts.get('TRUE', 0)} pass, {pass_counts.get('FALSE', 0)} flagged: "
        + ", ".join(f"{key}={value}" for key, value in sorted(error_counts.items()))
        + ".\n"
        "- Policy C labels preserved: BID-049 and GVR-095 `version_mismatch`; GAS-054 `source_unverified`.\n"
        "- Additional disclosed flag: POW-024 `vendor_1_dong` (one-VND vendor difference).\n\n"
        "## Provenance\n\n"
        "- 12 rows: TV1 visual verification from the 2026-12-06 locked-rebuild ledger.\n"
        "- 1 row: TV1 partial verification upgraded with TV5 combined evidence (SSB-035).\n"
        "- 5 rows: TV1 five-case manual evidence (TV5-024, 049, 054, 095, 100).\n"
        "- 82 rows: TV5's independent PDF review, not a second TV1 visual pass.\n\n"
        "## Limits\n\n"
        "The base package still reports 12 verified / 1 partial / 87 pending. This is an "
        "additive reconciliation, not a claim that TV1 visually re-checked all 100 PDFs. "
        "Candidate line locators are page-anchored but their exact printed code or label "
        "was not human-verified by TV1; they are marked `candidate` in the CSV. "
        "TV5's original CSV had 95 TRUE / 5 FALSE; the reconciled 96 TRUE / 4 FALSE "
        "reflects the five-case resolution of TV5-100 and the corrected TV5-095 value.\n\n"
        "## Reproduction\n\n"
        "```powershell\n"
        "python scripts/reconcile_tv5_locator_support.py --write\n"
        "python scripts/reconcile_tv5_locator_support.py --check\n"
        "```\n",
        encoding="utf-8",
    )

    checksum_lines = []
    for path in sorted(OUT_DIR.glob("*")):
        if path.name == checksums_path.name or not path.is_file():
            continue
        checksum_lines.append(f"{sha256_file(path)}  {path.name}")
    checksums_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    summary["detail_outputs"] = {
        "directory": OUT_DIR.relative_to(ROOT).as_posix(),
        "csv": {
            "path": detail_csv.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(detail_csv),
        },
        "json": {
            "path": detail_json.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(detail_json),
        },
        "readme": {
            "path": readme_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(readme_path),
        },
        "checksums": {
            "path": checksums_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(checksums_path),
        },
    }
    PUBLIC_SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {detail_csv.relative_to(ROOT)}")
    print(f"WROTE {detail_json.relative_to(ROOT)}")
    print(f"WROTE {PUBLIC_SUMMARY.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
