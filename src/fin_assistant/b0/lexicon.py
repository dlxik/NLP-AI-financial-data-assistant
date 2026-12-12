"""Từ vựng quy tắc của B0 — mọi mẫu viết trên văn bản **đã bỏ dấu, viết thường** (xem ``normalize``).

Thứ tự trong mỗi danh sách là thứ tự ưu tiên: mẫu cụ thể/dài trước, mẫu chung sau. Mỗi đoạn đã
khớp bị "tiêu thụ" (thay bằng khoảng trắng) nên mẫu chung không khớp lại phần của mẫu cụ thể.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# --- nhãn đặc biệt cho chỉ số -------------------------------------------------
AMBIG_PROFIT = "@ambiguous_profit"
AMBIG_MARGIN = "@ambiguous_margin"
AMBIG_ROE = "@ambiguous_roe"
UNSUPPORTED = "@unsupported"


@dataclass(frozen=True)
class MetricPattern:
    pattern: re.Pattern[str]
    target: str  # id chỉ số | AMBIG_* | UNSUPPORTED
    label: str = ""  # mô tả cho thông điệp (chỉ số ngoài danh mục / giả định)
    assumption: str | None = None  # giả định "nhẹ" luôn hiển thị (vd "doanh thu" → doanh thu thuần)


def _p(regex: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![a-z0-9]){regex}(?![a-z0-9])")


METRIC_PATTERNS: tuple[MetricPattern, ...] = (
    # --- lớp 2: tỷ số (viết trước vì chứa từ của lớp 1) -------------------------
    MetricPattern(_p(r"(?:bien|ty suat) (?:loi nhuan|lai) gop|bien gop|gross margin"
                     r"|(?:ty le )?loi nhuan gop tren doanh thu(?: thuan)?"), "gross_margin"),
    MetricPattern(_p(r"(?:bien|ty suat) (?:loi nhuan|lai) (?:rong|sau thue|thuan)|bien rong|net margin"
                     r"|(?:ty le )?loi nhuan (?:rong|sau thue) tren doanh thu(?: thuan)?"), "net_margin"),
    MetricPattern(_p(r"(?:bien|ty suat) (?:loi nhuan|lai)"), AMBIG_MARGIN),
    # ROE không nằm ở đây: parser xử lý riêng (ROE_RE + ROE_FORMULA_RE) để chọn đúng cơ sở
    # roe_ttm (cổ đông mẹ, chính thức) / roe_total (tổng, quy ước pilot TV4) — xem ROE_BASIS.
    MetricPattern(_p(r"roa|ty suat (?:loi nhuan )?tren tong tai san|ty suat sinh loi tren tong tai san"),
                  "roa_ttm"),
    MetricPattern(_p(r"no vay(?: tren von chu(?: so huu)?)?|vay no|no vay rong"), UNSUPPORTED,
                  "nợ vay (danh mục chỉ có nợ phải trả)"),
    MetricPattern(_p(r"(?:ty le |he so )?no phai tra (?:tren|/) ?(?:tong )?von chu(?: so huu)?"
                     r"|no ?/ ?(?:tong )?von chu(?: so huu)?"
                     r"|d ?/ ?e|don bay tai chinh|he so no(?: tren von chu(?: so huu)?)?"),
                  "liabilities_to_equity", assumption="hiểu 'nợ' là nợ phải trả (mã 300), không phải nợ vay"),
    MetricPattern(_p(r"no phai tra|tong no(?: phai tra)?"), "total_liabilities"),
    MetricPattern(_p(r"tong tai san|quy mo tai san"), "total_assets"),
    MetricPattern(_p(r"von chu so huu|vcsh|von chu"), "equity_parent",
                  assumption="vốn chủ sở hữu thuộc cổ đông công ty mẹ (400 − 429)"),
    # --- ngân hàng ---------------------------------------------------------------
    MetricPattern(_p(r"thu nhap lai thuan|nii"), "bank_nii"),
    MetricPattern(_p(r"tong thu nhap hoat dong|tong thu nhap thuan hoat dong"), "bank_toi"),
    MetricPattern(_p(r"thu nhap lai va (?:cac khoan )?(?:thu nhap )?tuong tu|thu nhap lai"), "bank_interest_income"),
    # --- ngoài danh mục (B0 từ chối có lý do, không đoán) --------------------------
    MetricPattern(_p(r"doanh thu (?:hoat dong )?tai chinh"), UNSUPPORTED, "doanh thu hoạt động tài chính"),
    MetricPattern(_p(r"loi nhuan truoc thue|lntt|lai truoc thue"), UNSUPPORTED, "lợi nhuận trước thuế"),
    MetricPattern(_p(r"ebitda|ebit|dong tien tu do|fcf|nim|no xau|eps|p ?/ ?e|p ?/ ?b|co tuc|gia co phieu"
                     r"|von hoa|luu chuyen tien|dong tien|hang ton kho|gia von"), UNSUPPORTED,
                  "chỉ số chưa có trong danh mục (EPS, EBITDA, dòng tiền, P/E, nợ xấu…)"),
    # --- lớp 1 -------------------------------------------------------------------
    MetricPattern(_p(r"loi nhuan gop|lai gop"), "gross_profit"),
    MetricPattern(_p(r"(?:loi nhuan sau thue|lnst|lai rong|loi nhuan|lai)(?: thuoc| cua| danh cho)?"
                     r"(?: co dong)? (?:cong ty me|cty me|me)"), "npat_parent"),
    MetricPattern(_p(r"loi nhuan sau thue|lnst|lai sau thue"), "npat"),
    MetricPattern(_p(r"loi nhuan rong|lai rong|loi nhuan|lai"), AMBIG_PROFIT),
    MetricPattern(_p(r"doanh thu thuan"), "net_revenue"),
    MetricPattern(_p(r"doanh thu(?: ban hang)?(?: va cung cap dich vu)?|doanh so"), "net_revenue",
                  assumption="hiểu 'doanh thu' là doanh thu thuần (B02-DN mã 10)"),
)

# --- ROE: hai cơ sở tính (quy ước chốt 30/11/2026, docs/specs/danh-muc-chi-so-de-xuat.md mục ROE) ---
ROE_RE = _p(r"(?:roe|ty suat (?:loi nhuan |sinh loi )?tren von chu(?: so huu)?)")
# Câu tự nêu công thức "LNST … chia … vốn chủ": là định nghĩa của ROE, không phải 2 chỉ số riêng.
ROE_FORMULA_RE = _p(r"(?:(?:lay|bang|dung) )?(?:tong )?(?:loi nhuan sau thue|lnst)[^.;]*?chia[^.;]*?von chu(?: so huu)?")
ROE_TOTAL_CUES = _p(r"(?:(?<!khong )gom (?:ca )?loi ich (?:cua )?(?:co dong )?khong kiem soat"
                    r"|tong (?:loi nhuan sau thue|lnst)|tong von chu(?: so huu)?|toan bo (?:loi nhuan sau thue|lnst))")
ROE_PARENT_CUES = _p(r"(?:(?:co dong |thuoc )(?:cua )?(?:cong ty |cty )?me|cong ty me|khong gom loi ich)")
# Tử/mẫu của ROE — chỉ coi là thành phần ROE khi câu có dấu hiệu cơ sở (TOTAL/PARENT_CUES);
# không có dấu hiệu thì "ROE và LNST" vẫn là hai chỉ số → B0 từ chối.
ROE_COMPONENT_RE = _p(r"(?:(?:tong |toan bo |binh quan )?(?:loi nhuan sau thue|lnst|von chu so huu|vcsh|von chu))")
ROE_DEFAULT = "roe_ttm"
ROE_DEFAULT_ASSUMPTION = ("hiểu 'ROE' theo định nghĩa chính thức: LNST cổ đông công ty mẹ 4 quý / VCSH "
                          "cổ đông mẹ bình quân (không gồm lợi ích CĐ không kiểm soát)")
ROE_TOTAL_ASSUMPTION = ("câu hỏi nêu cơ sở tổng — ROE = tổng LNST 4 quý / tổng VCSH bình quân "
                        "(gồm lợi ích CĐ không kiểm soát)")
ROE_CONFLICT_QUESTION = ("Câu hỏi nêu cả cơ sở cổ đông công ty mẹ lẫn cơ sở tổng (gồm lợi ích không kiểm soát). "
                         "Bạn muốn tính ROE theo cơ sở nào?")

# Câu tự giải thích công thức của chính chỉ số được hỏi ("Biên LN ròng…? Dùng LNST toàn bộ chia doanh
# thu thuần"): tử/mẫu nêu sau "chia" là định nghĩa, không phải chỉ số thứ hai (xem B0Parser._metric).
FORMULA_DIVIDE_RE = _p(r"chia(?: cho)?")
# Vế loại trừ ("Không dùng nợ vay hoặc vốn mẹ") đến hết mệnh đề: chỉ số nêu trong đó không phải chỉ số
# được hỏi. Không gồm "không gồm …" vì đó là dấu hiệu cơ sở ROE (ROE_PARENT_CUES).
EXCLUSION_RE = _p(r"khong (?:dung|lay|tinh|su dung|phai la)(?![a-z0-9])[^.;?!]*")

# "theo (cùng) bản BCTC quý IV" = tài liệu nguồn, không phải kỳ được hỏi (chỉ khi không kèm năm).
SOURCE_DOC_RE = _p(r"(?:(?:theo|dung|cung|cac) )*(?:ban|phien ban) (?:bctc|bao cao(?: tai chinh)?)"
                   r"(?: hop nhat| rieng)? (?:quy|q) ?(?:iv|i{1,3}|[1-4])(?!\s*(?:/|-|nam)?\s*\d{4})")
# Hỏi mức thay đổi bằng đơn vị tiền ("tăng bao nhiêu VND/đồng/tỷ") — chênh lệch tuyệt đối, không phải %.
ABS_CHANGE_RE = _p(r"(?:(?:tang|giam|thay doi|chenh lech)(?: them)? bao nhieu (?:vnd|dong|ty|trieu|nghin ty)"
                   r"|chenh lech tuyet doi|tang tuyet doi)")

# Từ viết tắt chỉ khớp trên văn bản gốc **viết hoa** (tránh "tôi" → TOI).
CASE_SENSITIVE_METRICS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<![A-Za-z])TOI(?![A-Za-z])"), "bank_toi"),
)

AMBIGUITIES = {
    AMBIG_PROFIT: {
        "default": "npat_parent",
        "candidates": ("npat_parent", "npat", "gross_profit"),
        "assumption": "hiểu 'lợi nhuận' là LNST của cổ đông công ty mẹ (mã 61)",
        "question": "Bạn muốn xem loại lợi nhuận nào: LNST cổ đông công ty mẹ, LNST toàn bộ hay lợi nhuận gộp?",
    },
    AMBIG_MARGIN: {
        "default": None,  # không có mặc định hợp lý → luôn hỏi làm rõ
        "candidates": ("gross_margin", "net_margin"),
        "assumption": None,
        "question": "Bạn muốn xem biên lợi nhuận gộp hay biên lợi nhuận ròng?",
    },
    AMBIG_ROE: {
        "default": None,  # câu tự mâu thuẫn về cơ sở → không tự chọn thay người dùng
        "candidates": ("roe_ttm", "roe_total"),
        "assumption": None,
        "question": ROE_CONFLICT_QUESTION,
    },
}

# --- mã / nhóm mã -------------------------------------------------------------
# Mã 3 ký tự; hậu tố "_X" cho mã giả lập của bảng tự tạo (SYN_A, SYN_BANK — tập Dev GĐ2).
TICKER_RE = re.compile(r"(?<![A-Za-z0-9_])([A-Z][A-Z0-9]{2}(?:_[A-Z0-9]+)?)(?![A-Za-z0-9_])")
NOT_TICKERS = frozenset({
    "ROE", "ROA", "TTM", "YOY", "QOQ", "NII", "TOI", "EPS", "VND", "CIR", "NIM", "FCF", "BCTC", "USD",
    "HOSE", "HNX", "DTT", "CSH", "LNG", "BĐS", "CEO", "GDP", "ETF", "IPO", "LDR", "CAR", "NPL",
    "III", "VII", "XII", "XIV", "XIII",  # số La Mã (quý III, mục VII…)
    "VAS", "IAS",  # chuẩn mực kế toán ("BCTC hợp nhất/VAS") — không phải mã cổ phiếu
})
UNIVERSE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (_p(r"(?:cac |nhom |nhung )?ngan hang|nhom bank"), "bank"),
    (_p(r"(?:cac |nhom )?(?:doanh nghiep|cong ty) phi tai chinh"), "non_financial"),
    (_p(r"vn30|vn 30|tat ca(?: cac)?(?: ma| cong ty| doanh nghiep| co phieu)?|toan bo(?: cac)?(?: ma)?"
        r"|cac ma|cac cong ty|cac doanh nghiep|nhung cong ty|nhung doanh nghiep|cac co phieu"
        r"|cong ty nao|doanh nghiep nao|ma nao|co phieu nao"), "all"),
)

# --- kỳ -----------------------------------------------------------------------
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "mot": 1, "nhat": 1, "hai": 2, "ba": 3, "bon": 4, "tu": 4}
_Q = r"(iv|i{1,3}|[1-4]|mot|nhat|hai|ba|bon|tu)"
QUARTER_YEAR_RE = _p(rf"(?:quy|q)\s*{_Q}\s*(?:/|-|\s)\s*(?:nam\s*)?(\d{{4}})")
YEAR_QUARTER_RE = _p(r"(\d{4})\s*[-/ ]?\s*q([1-4])")
QUARTER_ONLY_RE = _p(rf"(?:quy|q)\s*{_Q}")
MONTHS_WORDS = {"ba": 3, "sau": 6, "chin": 9, "muoi hai": 12}
YTD_MONTHS_RE = _p(r"(3|6|9|12|ba|sau|chin|muoi hai)\s*thang(?:\s*dau)?(?:\s*nam)?(?:\s*(?:nam\s*)?(\d{4}))?")
HALF_YEAR_RE = _p(r"(?:nua dau nam|ban nien|6 thang dau nam)(?:\s*(?:nam\s*)?(\d{4}))?")
YTD_WORD_RE = _p(r"luy ke(?: tu dau nam)?(?: den)?|tu dau nam(?: den)?")
TTM_RE = _p(r"(?:4|bon) quy (?:gan nhat|gan day|lien tiep gan nhat)|12 thang (?:gan nhat|gan day|qua)|ttm"
            r"|(?:4|bon) quy (?:lien tiep )?(?:tinh )?den")
YEAR_RE = _p(r"(?:ca |trong |cua )?nam (?:tai chinh )?(\d{4})")
# Ngày cuối quý Q1–Q3 ("tại 30/09/2024") → quý tương ứng. Ngày 31/12 vẫn theo quy tắc "năm" (số cả năm cho
# flow, số dư cuối năm cho stock); ngày không phải cuối quý không khớp.
QUARTER_END_DATE_RE = _p(r"(31|30)\s*[/-]\s*(0?3|0?6|0?9)\s*[/-]\s*(\d{4})")
QUARTER_END_DAYS = {3: 31, 6: 30, 9: 30}
# "doanh thu riêng Q3", "riêng quý III": quý đơn lẻ dù câu có nhắc tới số lũy kế (vd "tính từ hai số lũy kế").
SINGLE_QUARTER_RE = _p(rf"rieng\s+(?:quy|q)\s*{_Q}")
SINGLE_QUARTER_PREFIX_RE = _p(rf"rieng(?=\s+(?:quy|q)\s*{_Q})")
BARE_YEAR_RE = _p(r"((?:19|20)\d{2})")
LATEST_RE = _p(r"(?:quy |ky )?(?:gan nhat|moi nhat|hien tai|hien nay|vua qua|vua roi|gan day nhat)")

# --- phép so sánh --------------------------------------------------------------
QOQ_RE = _p(r"so voi quy (?:lien )?truoc(?: do)?|qoq|quy truoc")
YOY_RE = _p(r"so voi cung ky(?: nam (?:truoc|ngoai))?|cung ky(?: nam (?:truoc|ngoai))?|yoy"
            r"|so voi (?:nam|ky) (?:truoc|ngoai)")
CHANGE_RE = _p(r"tang truong|tang (?:bao nhieu|them|hay giam)|giam bao nhieu|thay doi|bien dong|tang giam"
               r"|tang hay giam")
PP_RE = re.compile(r"diem (?:phan tram|%)|(?<![a-z])pp(?![a-z])|percentage point")
PERCENT_WORD_RE = re.compile(r"%|phan tram")

# --- xếp hạng / lọc ------------------------------------------------------------
TOP_N_RE = _p(r"top\s*(\d+)|(\d+)\s*(?:ma|cong ty|doanh nghiep|ngan hang|co phieu|dn)")
DESC_RE = _p(r"cao nhat|lon nhat|nhieu nhat|dan dau|tot nhat|manh nhat|top")
ASC_RE = _p(r"thap nhat|nho nhat|it nhat|kem nhat|yeu nhat|cuoi bang")
RANK_ALL_RE = _p(r"xep hang|sap xep")

_COMP_WORDS = (
    ("khong vuot qua", "<="), ("khong qua", "<="), ("toi da", "<="), ("<=", "<="),
    ("khong duoi", ">="), ("it nhat", ">="), ("toi thieu", ">="), (">=", ">="), ("tu", ">="),
    ("vuot qua", ">"), ("vuot", ">"), ("lon hon", ">"), ("cao hon", ">"), ("tren", ">"), (">", ">"),
    ("nho hon", "<"), ("thap hon", "<"), ("duoi", "<"), ("<", "<"),
)
COMP_OPS = dict(_COMP_WORDS)
COMP_RE = re.compile(
    r"(?<![a-z0-9])(?P<op>" + "|".join(re.escape(w) for w, _ in _COMP_WORDS) + r")\s*"
    r"(?P<num>-?\d+(?:[.,]\d+)*)\s*"
    r"(?P<unit>%|phan tram|nghin ty|ngan ty|ty(?: dong)?|trieu(?: dong)?|lan)?(?![a-z0-9])"
)
SIGN_RE = _p(r"(?:bi |co (?:gia tri )?)?(am|duong)")
# Mệnh đề ràng buộc cách tính ("chặn khi có điểm vốn chủ <=0", "dừng nếu mẫu số bằng 0"): là quy tắc
# số liệu khó mà thư viện đã áp dụng, không phải điều kiện lọc mã → tiêu thụ trước bước lọc/chỉ số.
GUARD_CLAUSE_RE = _p(r"(?:chan|dung|bao loi|khong tinh|bo qua)\s+(?:khi|neu)[^.;?!]*")
SCREEN_CUE_RE = _p(r"nao|nhung|loc|liet ke")
