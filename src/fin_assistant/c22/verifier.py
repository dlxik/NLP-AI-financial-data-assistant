"""Trình kiểm tra trước thực thi (Pre-execution Verifier) cho kế hoạch ``c-query-2.2``."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from ..semantic.catalog import FLOW, METRICS
from .schema import CALC_OPS, C22_EXTRA_METRICS, LOOKUP_OPS, C22Response, PlanStep, SubQueryPlan, calc_unit

_YEAR_RE = re.compile(r"\b(20[1-3]\d)\b")
_QUARTER_RE = re.compile(r"\b(?:q|quy\s*)([1-4])\s*[/\-]?\s*(20[1-3]\d)?\b")
_YEAR_TAIL = r"(?:\s*(?:/|-)?\s*(?:dau\s+)?(?:nam\s+)?(?:nay\b|20[1-3]\d\b))?"
# "lũy kế đến hết quý 3", "từ đầu năm đến 30/9": mốc cuối của số lũy kế, không phải quý đơn lẻ.
_YTD_UNTIL_RE = re.compile(
    r"\b(?:luy ke|cong don|tu dau nam)(?:\s+(?:tu|dau|nam|tinh|den|toi|het|cuoi|ngay))*\s+"
    r"(?:(?:quy\s*|q)(?P<q>[1-4])|(?:3[01]\s*/\s*|thang\s*)0?(?P<m>3|6|9|12))\b" + _YEAR_TAIL
)
# Bỏ qua "12 tháng 9" (ngày tháng) và "3 tháng cuối năm", "12 tháng gần nhất" (không tính từ đầu năm).
_MONTHS_RE = re.compile(
    r"\b(?P<n>3|6|9|12|ba|sau|chin|muoi hai)(?:\s*thang\b|(?<=\d)[tm](?=\b|20\d{2}))(?!\s*\d{1,2}\b)"
    r"(?!\s*(?:cuoi|gan|qua|truoc|tiep|lien|ket thuc|cua quy|quy))(?:\s+dau)?" + _YEAR_TAIL
)
_MONTH_WORDS = {"ba": 3, "sau": 6, "chin": 9, "muoi hai": 12}
_FULL_YEAR_RE = re.compile(r"\b(?:ca nam|luy ke nam)\b" + _YEAR_TAIL)
_QUARTER_MENTION_RE = re.compile(r"\b(?:20\d{2}\s*q(?P<a>[1-4])\b|(?:quy\s*|q\s*)(?P<b>[1-4])\b" + _YEAR_TAIL + ")")
# Câu cần thêm quý khác ngoài quý được nêu: so với quý trước, hoặc một khoảng nhiều quý.
_OTHER_QUARTERS_RE = re.compile(r"\b(?:quy (?:lien )?(?:truoc|ke|sau)|qoq|den (?:het )?(?:quy|q)|cac quy|tung quy|moi quy)\b")
_CUMULATIVE_CUE_RE = re.compile(r"\b(?:luy ke|cong don|tu dau nam|\d+\s*thang|(?:ba|chin|muoi hai)\s+thang)\b")
_TIMES_CUE_RE = re.compile(r"\b(?:(?:may|bao nhieu)\s+lan|(?:don vi|theo(?: so)?)\s+lan)\b")
_RATIO_CUE_RE = re.compile(
    r"\b(?:ty\s+(?:le|trong)|(?:may|bao nhieu)\s+phan(?:\s+tram)?|chiem bao nhieu|toc do tang|tang truong)\b"
    r"|\b(?:may|bao nhieu)\s*%"
)
_AVG_NEGATION_RE = re.compile(
    r"\b(?:thay vi|khong\s+(?:lay|tinh|dung|phai)|chu khong(?:\s+(?:lay|tinh|dung|phai))?)\s+binh quan\b"
)
_CLOSING_BALANCE_RE = re.compile(
    r"\bso\s+(?:cuoi\s+(?:nam|ky)|chot nam|khoa so)\b"
    r"|\b(?:mau so|so du|von|tai san)\b[^.;?]{0,45}\b"
    r"(?:cuoi\s+(?:nam|ky)|chot nam|ket thuc nam|khoa so|(?<!nam ket thuc )31\s*/\s*12)\b"
)
_AVERAGE_OR_OPENING_RE = re.compile(r"\b(?:binh quan|trung binh|dau\s+(?:nam|ky|(?:va\s+)?cuoi))\b")
_NEGATED_BALANCE_RE = re.compile(r"\b(?:khong\s+(?:lay|dung|chia cho)|thay vi)\s*$")
_PROFIT_CUE_RE = re.compile(r"\b(?:lnst|loi nhuan|lai sau thue)\b")
_BALANCE_CUE_RE = re.compile(r"\b(?:bang can doi|so du|von|vcsh|tai san|no phai tra|roe|roa)\b")
_NCI_BALANCE_CUE_RE = re.compile(r"\b(?:loi ich|so du|von)\b[^.;?]{0,40}\b(?:khong kiem soat|thieu so)\b")
_CHANGE_CUE_RE = re.compile(r"\b(?:thay doi|bien dong|chenh|tang|giam|dau nam|cuoi nam)\b")
_Q_ONLY_PHRASE_RE = re.compile(r"\b(?:rieng\s*(?:q|quy)\s*[1-4]|(?:q|quy)\s*[1-4]\s*rieng)\b")
_NCI_PROFIT_CUE_RE = re.compile(
    r"\b(?:khong kiem soat|co dong thieu so|khong thuoc(?: ve)? co dong(?: cong ty)? me|sau khi tru phan co dong me|con lai sau khi loai phan(?: cua)? co dong me)\b"
)
_NCI_SCOPE_QUALIFIER_RE = re.compile(
    r"\b(?:khong|da) (?:tinh|gom|bao gom) (?:phan (?:cua )?)?"
    r"(?:co dong khong kiem soat|co dong thieu so)\b"
)
_VND_CUE_RE = re.compile(r"\b(?:bao nhieu|don vi|theo)\s+vnd\b")
_WHOLE_TO_PARTS: dict[str, set[str]] = {
    "npat": {"npat_parent", "npat_nci"},
    "equity_total": {"equity_parent", "nci"},
}
# Các lỗi suy từ cách đặt câu tiếng Việt (soft): chỉ nhắc mô hình một lần trong chế độ repair.
# Mọi mã lỗi khác (mã chỉ số sai, sai cấu trúc, khác đơn vị toán hạng, dùng bảng làm toán hạng...)
# đều là lỗi chắc chắn (hard) và luôn chặn.
SOFT_VERIFIER_CODES: frozenset[str] = frozenset(
    {
        "missing_avg_step",
        "period_not_in_question",
        "missing_mentioned_year",
        "division_direction_mismatch",
        "subtraction_direction_mismatch",
    }
)
_STEP_YEAR_RE = re.compile(r"(20[1-3]\d)")
_PERIOD_YTD_RE = re.compile(r"^(?:(3|6|9|12)M|FY)20\d{2}$", re.IGNORECASE)
_PERIOD_Q_RE = re.compile(r"^20\d{2}Q[1-4]$", re.IGNORECASE)
_SUBANNUAL_CUE_RE = re.compile(
    r"\b(?:quy|thang|ttm|cuoi nam|cuoi ky|dau nam|ngay)\b|\b(?:3|6|9|12)m\s*20\d{2}\b"
    r"|\b\d{1,4}\s*[-/]\s*\d{1,2}(?:\s*[-/]\s*\d{1,4})?\b"
)
_SHARE_PATTERNS = (
    re.compile(r"\bty trong\s+(?:cua\s+)?([a-z0-9_ ]{3,60}?)\s+(?:trong|tren|so voi)\s+([a-z0-9_ ]{3,60})"),
    re.compile(
        r"([a-z0-9_ ]{3,60}?)\s+chiem\s+(?:ty trong|ty le|bao nhieu|may)"
        r"(?:\s+(?:bao nhieu|nao|la|phan|tram))*\s*%?\s+(?:(?:trong|cua)\s+)?([a-z0-9_ ]{3,60})"
    ),
)
_DIVISION_RE = re.compile(
    r"([a-z0-9_ ]{3,60}?)\s+(?:chiem bao nhieu phan tram|chia cho|tren)\s+([a-z0-9_ ]{3,60})"
)
_POOLED_RE = re.compile(r"\bcong don\b|(?<!lai )(?<!nhuan )\bgop (?:ca|hai|2|chung)\b")
_PARENT_ROE_CUES = re.compile(r"\b(co dong me|cong ty me|von me|cua me|roe me|lnst me)\b")
_TOTAL_ROE_CUES = re.compile(
    r"\b(?:(?:toan|ca) tap doan|hop nhat toan bo|roe toan bo|lnst toan bo|tong von|von tong|loi ich co dong khong kiem soat|tong lnst)\b"
)
_SCOPE_CHOICE_RE = re.compile(r"\b(?:chua\s+(?:ro|chon|xac dinh|quyet dinh)|hay|hoac)\b")

_METRIC_ALIASES: dict[str, tuple[str, ...]] = {
    "net_revenue": ("doanh thu thuan", "net_revenue"),
    "gross_profit": ("loi nhuan gop", "lai gop", "gross_profit"),
    "npat": ("loi nhuan sau thue toan tap doan", "lnst toan bo", "lnst hop nhat", "loi nhuan sau thue", "npat"),
    "npat_parent": ("loi nhuan sau thue co dong me", "lnst co dong me", "lnst cua co dong me", "lnst me", "npat_parent"),
    "total_assets": ("tong tai san", "tai san", "total_assets"),
    "total_liabilities": ("tong no", "no phai tra", "total_liabilities"),
    "equity_total": ("tong von chu so huu", "tong vcsh", "von chu hop nhat", "tong von chu", "von chu so huu", "equity_total"),
    "nci": ("loi ich co dong khong kiem soat", "loi ich khong kiem soat", "nci"),
    "equity_parent": ("von chu so huu co dong me", "vcsh co dong me", "von chu co dong me", "von co dong me", "von me", "equity_parent"),
    "bank_nii": ("thu nhap lai thuan", "nii", "bank_nii"),
    "bank_toi": ("tong thu nhap hoat dong", "toi", "bank_toi"),
    "bank_interest_income": ("thu nhap lai va cac khoan tuong tu", "thu nhap lai", "bank_interest_income"),
    "gross_margin": ("bien loi nhuan gop", "bien lai gop", "gross_margin"),
    "net_margin": ("bien loi nhuan rong", "bien loi nhuan", "net_margin"),
    "roe_ttm": ("roe co dong me", "roe", "roe_ttm"),
    "roe_total": ("roe tong", "roe toan tap doan", "roe_total"),
    "roa_ttm": ("roa", "roa_ttm"),
    "liabilities_to_equity": ("no phai tra tren von chu", "no tren von chu", "liabilities_to_equity"),
}


@dataclass(frozen=True)
class VerificationIssue:
    """Một lỗi đối chiếu giữa kế hoạch con và câu hỏi tiếng Việt gốc."""

    code: str
    step_id: str | None
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "step_id": self.step_id, "message": self.message}


def _norm_vi(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_text.lower()).strip()


def _step_signature(step: PlanStep, by_id: dict[str, PlanStep]) -> tuple[str | None, str | None, str]:
    """Xác định loại chỉ số (kể cả khái niệm phái sinh ``cogs``) và kỳ đại diện của bước."""
    if step.op in LOOKUP_OPS:
        default_unit = (
            METRICS[step.metric].unit
            if step.metric in METRICS
            else (C22_EXTRA_METRICS[step.metric]["unit"] if step.metric in C22_EXTRA_METRICS else "")
        )
        return step.metric, step.period, step.unit or default_unit
    if step.op == "subtract" and len(step.operands) == 2:
        left = by_id[step.operands[0]]
        right = by_id[step.operands[1]]
        if left.metric == "net_revenue" and right.metric == "gross_profit":
            return "cogs", left.period or right.period, "VND"
    return None, None, step.unit or ""


def _infer_static_unit(step: PlanStep, by_id: dict[str, PlanStep]) -> str | None:
    """Đơn vị mà bộ thực thi sẽ trả, suy từ chỉ số và phép tính; không tin ``step.unit`` do mô hình khai."""
    if step.op in LOOKUP_OPS and step.metric in C22_EXTRA_METRICS:
        return C22_EXTRA_METRICS[step.metric]["unit"]
    if step.op in LOOKUP_OPS and step.metric in METRICS:
        if step.change_unit == "pp":
            return "pp"
        if step.change_unit == "pct":
            return "ratio"
        if step.change_unit == "vnd":
            return "VND"
        if step.change in ("yoy", "qoq"):
            return "ratio" if METRICS[step.metric].unit == "VND" else "pp"
        return METRICS[step.metric].unit
    if step.op in CALC_OPS and len(step.operands) == 2:
        left, right = (_infer_static_unit(by_id[sid], by_id) for sid in step.operands)
        return calc_unit(step.op, left, right, step.unit)
    return None


def _infer_output_unit(plan: SubQueryPlan, by_id: dict[str, PlanStep]) -> str | None:
    """Đơn vị đầu ra thật, kể cả quy tắc ``output_unit='times'`` ở bước chia cuối của bộ thực thi."""
    step = by_id[plan.output_step or ""]
    unit = _infer_static_unit(step, by_id)
    if unit == "ratio" and step.op == "divide" and plan.output_unit == "times":
        return "times"
    return unit


def _match_concept(phrase: str) -> str | None:
    norm = _norm_vi(phrase)
    if "gia von" in norm:
        return "cogs"
    matches: list[tuple[int, str]] = []
    for concept, aliases in _METRIC_ALIASES.items():
        for alias in aliases:
            if alias in norm:
                matches.append((len(alias), concept))
    if not matches:
        return None
    matches.sort(reverse=True)
    return matches[0][1]


def _step_matches_concept(step: PlanStep, concept: str, by_id: dict[str, PlanStep]) -> bool:
    sig, _, _ = _step_signature(step, by_id)
    if sig == concept:
        return True
    if step.op == "subtract" and concept == "cogs" and len(step.operands) == 2:
        l_sig, _, _ = _step_signature(by_id[step.operands[0]], by_id)
        r_sig, _, _ = _step_signature(by_id[step.operands[1]], by_id)
        return l_sig == "net_revenue" and r_sig == "gross_profit"
    return False


def _step_concept(step: PlanStep, by_id: dict[str, PlanStep]) -> str | None:
    """Khái niệm của một bước, giữ nguyên qua phép cộng/bình quân nhiều kỳ của cùng một chỉ tiêu."""
    if step.op in LOOKUP_OPS:
        return step.metric if step.change is None else None
    if len(step.operands) != 2:
        return None
    left, right = (_step_concept(by_id[sid], by_id) for sid in step.operands)
    if step.op in ("add", "avg"):
        return left if left == right else None
    if step.op == "subtract":
        return {
            ("npat", "npat_parent"): "npat_nci",
            ("equity_total", "nci"): "equity_parent",
            ("net_revenue", "gross_profit"): "cogs",
        }.get((left or "", right or ""))
    return None


def _share_direction(q_norm: str) -> tuple[str, str, str] | None:
    """(tử số, mẫu số, mã lỗi) của "tỷ trọng X trong Y" (lỗi chắc chắn) hoặc "X chiếm bao nhiêu phần trăm Y" (mềm)."""
    for pattern, code in zip(_SHARE_PATTERNS, ("share_ratio_direction_mismatch", "division_direction_mismatch")):
        m = pattern.search(q_norm)
        if not m:
            continue
        part, whole = (
            "npat_nci"
            if _NCI_PROFIT_CUE_RE.search(text) and re.search(r"\b(?:lnst|loi nhuan|lai sau thue)\b", text)
            else _match_concept(text)
            for text in m.groups()
        )
        if part and whole and part != whole:
            return part, whole, code
    return None


def _asked_windows(q_norm: str) -> tuple[set[int], set[int]] | None:
    """Cửa sổ kỳ câu hỏi nêu: (các quý đơn lẻ, các độ dài lũy kế theo tháng).

    Trả ``None`` khi câu không nêu hoặc nêu theo cách chưa đọc chắc được, để không chặn nhầm.
    """
    months: set[int] = set()

    def until(m: re.Match[str]) -> str:
        months.add(int(m["q"]) * 3 if m["q"] else int(m["m"]))
        return " "

    def length(m: re.Match[str]) -> str:
        months.add(_MONTH_WORDS.get(m["n"]) or int(m["n"]))
        return " "

    def full_year(_: re.Match[str]) -> str:
        months.add(12)
        return " "

    text = _YTD_UNTIL_RE.sub(until, q_norm)
    if months and _QUARTER_MENTION_RE.search(text) and not _Q_ONLY_PHRASE_RE.search(text):
        return None  # vd "lũy kế quý 1 và quý 2"
    before = len(months)
    text = _MONTHS_RE.sub(length, text)
    text = _FULL_YEAR_RE.sub(full_year, text)
    quarters = {int(m["a"] or m["b"]) for m in _QUARTER_MENTION_RE.finditer(text)}
    if quarters and _OTHER_QUARTERS_RE.search(text):
        quarters = {1, 2, 3, 4}
    text = _QUARTER_MENTION_RE.sub(" ", text)
    if len(months) > before or before:
        text = re.sub(r"\b(?:luy ke|cong don|tu dau nam)\b", " ", text)
    if (not months and not quarters) or _CUMULATIVE_CUE_RE.search(text):
        return None
    # Còn nhắc năm ở chỗ khác ("quý 4/2024 so với năm 2024") thì số cả năm cũng hợp lệ.
    if re.search(r"\b(?:nam|20[1-3]\d)\b", re.sub(r"\b(?:cung ky )?nam (?:truoc|ngoai)\b", " ", text)):
        months.add(12)
    return quarters, months


def _bridge_steps(plan: SubQueryPlan, by_id: dict[str, PlanStep]) -> set[str]:
    """Các bước tra được ghép để suy kỳ khác, vd 9M = Q1 + Q2 + Q3 hoặc Q3 = 9M − 6M."""

    def leaves(step: PlanStep) -> list[PlanStep]:
        if step.op in LOOKUP_OPS:
            return [step]
        if step.op in ("add", "subtract"):
            return [leaf for sid in step.operands for leaf in leaves(by_id[sid])]
        return []

    exempt: set[str] = set()
    for step in plan.steps:
        if step.op not in ("add", "subtract"):
            continue
        groups: dict[tuple[str | None, tuple[str, ...], str], list[PlanStep]] = {}
        for leaf in leaves(step):
            year = _STEP_YEAR_RE.search(leaf.period or "")
            if year:
                groups.setdefault((leaf.metric, tuple(leaf.tickers), year.group(1)), []).append(leaf)
        for group in groups.values():
            if len({leaf.period for leaf in group}) > 1:
                exempt.update(leaf.step_id for leaf in group)
    return exempt


def _check_windows(q_norm: str, plan: SubQueryPlan, by_id: dict[str, PlanStep]) -> list[VerificationIssue]:
    """T6 — quý đơn lẻ, lũy kế n tháng và cả năm là các kỳ khác nhau (chỉ xét chỉ tiêu theo thời kỳ)."""
    asked = _asked_windows(q_norm)
    if asked is None:
        return []
    quarters, months = asked
    wanted = " hoặc ".join(
        [f"quý {n} đơn lẻ" for n in sorted(quarters)] + ["cả năm (FY)" if n == 12 else f"lũy kế {n} tháng ({n}M)" for n in sorted(months)]
    )
    exempt = _bridge_steps(plan, by_id)
    issues: list[VerificationIssue] = []
    for step in plan.steps:
        if (
            step.op not in LOOKUP_OPS
            or step.step_id in exempt
            or step.metric not in METRICS
            or METRICS[step.metric].kind not in (FLOW, "ratio_window")
        ):
            continue
        period = step.period or ""
        ytd = _PERIOD_YTD_RE.match(period)
        if ytd:
            wrong, same_kind = int(ytd.group(1) or 12) not in months, bool(months)
        elif _PERIOD_Q_RE.match(period):
            wrong, same_kind = int(period[-1]) not in quarters, bool(quarters)
        else:
            continue
        if wrong:
            issues.append(
                VerificationIssue(
                    code="flow_window_mismatch" if same_kind else "quarter_vs_ytd_mismatch",
                    step_id=step.step_id,
                    message=f"Câu hỏi yêu cầu {wanted} nhưng bước '{step.step_id}' chọn kỳ '{period}'.",
                )
            )
    return issues


def _is_soft_issue(code: str) -> bool:
    return code in SOFT_VERIFIER_CODES


def _has_roe_conflict(q_norm: str) -> bool:
    if "roe" not in q_norm or "khong gom" in q_norm:
        return False
    if _roe_pair_expected_order(q_norm) is not None:
        return False
    return bool(
        _PARENT_ROE_CUES.search(q_norm)
        and (
            _TOTAL_ROE_CUES.search(q_norm)
            or (_SCOPE_CHOICE_RE.search(q_norm) and re.search(r"\b(?:toan bo|hop nhat)\b", q_norm))
        )
    )


def _roe_scope(step: PlanStep, by_id: dict[str, PlanStep]) -> str | None:
    """Suy phạm vi ROE ('parent' | 'total') từ một bước tính tỷ lệ hoặc tra trực tiếp."""
    if step.op in LOOKUP_OPS:
        if step.metric == "roe_ttm":
            return "parent"
        if step.metric == "roe_total":
            return "total"
        return None
    if step.op == "divide" and len(step.operands) == 2:
        num = by_id.get(step.operands[0])
        if num is None:
            return None
        if num.metric == "npat_parent":
            return "parent"
        if num.metric == "npat":
            return "total"
    return None


def _check_roe_operand(step: PlanStep, by_id: dict[str, PlanStep]) -> VerificationIssue | None:
    if step.op != "divide" or len(step.operands) != 2:
        return None
    profit, equity = (_step_concept(by_id[key], by_id) for key in step.operands)
    if equity not in ("equity_total", "equity_parent"):
        return None
    expected_profit = "npat" if equity == "equity_total" else "npat_parent"
    if profit in ("npat", "npat_parent", "npat_nci") and profit != expected_profit:
        return VerificationIssue(
            code="roe_operand_scope_mismatch",
            step_id=step.step_id,
            message=f"Bước '{step.step_id}' tính ROE với '{equity}' phải dùng '{expected_profit}', không dùng '{profit}'.",
        )
    return None


_ROE_MENTION_RE = re.compile(
    r"\broe\s+(?:(?:cua|theo|tinh cho)\s+)?(?:rieng\s+)?"
    r"(?:(?P<total>toan bo|toan tap doan|hop nhat|tong)|(?:co dong\s+)?(?:cong ty\s+)?me)\b"
)
_ROE_DEN_BEFORE_RE = re.compile(r"\b(?:so voi|coi|chia(?: cho)?|mau so la)\s+(?:ca\s+)?$")
# "Chia ROE A cho ROE B": A là tử số, khác "ROE A chia ROE B" (ROE ngay sau "chia" là mẫu số).
_ROE_DIVIDE_BY_RE = re.compile(r"\bchia\s+((?:ca\s+)?roe\b(?:(?!\bchia\b)[^.,;?])*?)\s+cho\s+(?=(?:ca\s+)?roe\b)")
_ROE_NUM_BEFORE_RE = re.compile(r"\btu so la\s+$")
# Vai trò nêu ngay sau ROE. Không băng qua dấu câu hay "vốn", "số dư": "vốn bình quân làm mẫu số" nói về vốn.
_ROE_ROLE_AFTER_RE = re.compile(
    r"^(?:(?!\b(?:von|so du|tai san|lnst)\b)[^.,;?])*?\b(?:(?P<den>(?:lam|la) (?:mau so|goc|moc|mot lan|1(?: lan)?))|(?:lam|la) tu so)\b"
)
_ROE_RATIO_BETWEEN_RE = re.compile(r"\b(?:chia cho|tren|(?:gap|bang)\s+(?:may|bao nhieu)\s+lan)\b")
_ROE_GAP_BEFORE_RE = re.compile(r"\bgap\s+$")
_ROE_TIMES_AFTER_RE = re.compile(r"^[^.,;?]*?\b(?:may|bao nhieu)\s+lan\b")


def _roe_pair_expected_order(q_norm: str) -> tuple[str, str] | None:
    """Nếu câu so sánh/chia hai ROE ('toàn bộ' vs 'mẹ'), trả thứ tự phạm vi (tử số, mẫu số)."""
    q_norm = re.sub(
        r"\bty suat (?:sinh loi|loi nhuan) tren von (?:cua )?(?:toan bo co dong|toan tap doan)\b",
        "roe toan bo", q_norm,
    )
    q_norm = re.sub(r"\bty suat tuong ung cua (?:rieng )?co dong me\b", "roe me", q_norm)
    q_norm = _ROE_DIVIDE_BY_RE.sub(r"\1 chia cho ", q_norm)
    mentions = list(_ROE_MENTION_RE.finditer(q_norm))
    scopes = ["total" if m["total"] else "parent" for m in mentions]
    if len(set(scopes)) < 2:
        return None
    other = {"total": "parent", "parent": "total"}

    # 1. Câu nói rõ ROE nào là mẫu số/mốc so sánh, dù ROE đó đứng trước hay sau.
    dens: set[str] = set()
    for i, (m, scope) in enumerate(zip(mentions, scopes)):
        before = q_norm[: m.start()]
        after = q_norm[m.end() : mentions[i + 1].start() if i + 1 < len(mentions) else len(q_norm)]
        role = _ROE_ROLE_AFTER_RE.match(after)
        before_role = _ROE_DEN_BEFORE_RE.search(before)
        if (
            before_role
            and (not before_role[0].startswith("so voi") or _TIMES_CUE_RE.search(q_norm))
        ) or (role and role["den"]):
            dens.add(scope)
        if _ROE_NUM_BEFORE_RE.search(before) or (role and not role["den"]):
            dens.add(other[scope])
    if len(dens) == 1:
        den = dens.pop()
        return other[den], den
    if dens:
        return None
    # 2. "<ROE A> gấp mấy lần <ROE B>" hoặc "<ROE A> gấp <ROE B> mấy lần".
    for i in range(len(mentions) - 1):
        if scopes[i] == scopes[i + 1]:
            continue
        next_mention = mentions[i + 1]
        between = q_norm[mentions[i].end() : next_mention.start()]
        end = mentions[i + 2].start() if i + 2 < len(mentions) else len(q_norm)
        after = q_norm[next_mention.end() : end]
        if _ROE_RATIO_BETWEEN_RE.search(between) or (
            _ROE_GAP_BEFORE_RE.search(between)
            and not re.search(r"[.,;?]", between)
            and _ROE_TIMES_AFTER_RE.match(after)
        ):
            return scopes[i], scopes[i + 1]
    # 3. "Tỷ số giữa A và B". Chỉ liệt kê hai ROE thì chưa đủ để kết luận thứ tự.
    if re.search(r"\bt[yi] so giua\s+$", q_norm[: mentions[0].start()]):
        return scopes[0], other[scopes[0]]
    return None


def _check_profit_ratio(
    q_norm: str, plan: SubQueryPlan, by_id: dict[str, PlanStep],
) -> list[VerificationIssue]:
    """Check the final ratio, keeping intermediate subtractions available for other calculations."""
    output = by_id.get(plan.output_step)
    if output and output.op == "avg" and _POOLED_RE.search(q_norm) and not re.search(r"\b(?:trung binh|binh quan)\b", q_norm):
        ratios = [by_id[key] for key in output.operands]
        pairs = [tuple(_step_concept(by_id[key], by_id) for key in r.operands) for r in ratios if r.op == "divide"]
        if len(pairs) == 2 and pairs[0] == pairs[1] and None not in pairs[0]:
            return [VerificationIssue(
                code="pooled_ratio_mismatch", step_id=output.step_id,
                message=(
                    "Tỷ trọng gộp nhiều kỳ = tổng tử số các kỳ / tổng mẫu số các kỳ, không phải trung bình các tỷ trọng: "
                    "dùng 'add' cho tử số, 'add' cho mẫu số rồi 'divide'."
                ),
            )]
    if not output or output.op != "divide" or len(output.operands) != 2:
        return []
    num, den = (by_id[key] for key in output.operands)
    if not re.search(r"\b(?:lnst|lai sau thue|loi nhuan sau thue)\b", q_norm):
        return []
    nci_cue = _NCI_PROFIT_CUE_RE.search(q_norm)
    if nci_cue:
        if (
            re.search(r"\b(?:thay doi|bien dong|chenh(?: lech)?)\b[^.,;?]{0,60}$", q_norm[:nci_cue.start()])
            and num.op == "subtract"
            and len(num.operands) == 2
            and {by_id[key].metric for key in num.operands} == {"npat", "npat_parent"}
            and all(by_id[key].change is None for key in num.operands)
        ):
            return [VerificationIssue(
                code="profit_change_ratio_mismatch", step_id=output.step_id,
                message="Chia chênh lệch LNST của cổ đông không kiểm soát giữa hai kỳ cho chênh lệch LNST hợp nhất giữa hai kỳ.",
            )]
        return []
    if not _PARENT_ROE_CUES.search(q_norm) or not re.search(r"\b(?:ty so|ty trong|ty le|chiem|bao nhieu phan)\b", q_norm):
        return []
    if num.op == "subtract" and den.metric == "npat" and [
        by_id[key].metric for key in num.operands
    ] == ["npat", "npat_parent"]:
        return [VerificationIssue(
            code="profit_share_scope_mismatch", step_id=output.step_id,
            message="Tử số phải là LNST cổ đông mẹ (npat_parent), không lấy phần còn lại sau khi trừ LNST mẹ.",
        )]
    if num.op == den.op == "add" and plan.output_period:
        years = set(_YEAR_RE.findall(q_norm))
        if len(years) == 2 and re.search(r"\b(?:cong don|gop|tong)\b", q_norm):
            latest = max(years)
            if latest not in plan.output_period and all(
                {year for key in step.operands for year in _STEP_YEAR_RE.findall(by_id[key].period or "")} == years
                for step in (num, den)
            ):
                return [VerificationIssue(
                    code="aggregate_period_mismatch", step_id=output.step_id,
                    message=f"Kỳ đầu ra của tỷ lệ cộng dồn hai năm là FY{latest}. Giữ nguyên các bước lấy số liệu.",
                )]
    return []


def _check_directions(
    q_norm: str,
    response: C22Response,
    by_id: dict[str, PlanStep],
) -> list[VerificationIssue]:
    issues: list[VerificationIssue] = []

    sub_match = re.search(r"([a-z0-9_ ]{3,60}?)\s+tru\s+(?:di\s+)?([a-z0-9_ ]{3,60})", q_norm)
    sub_left_c = _match_concept(sub_match.group(1)) if sub_match else None
    sub_right_c = _match_concept(sub_match.group(2)) if sub_match else None

    div_match = _DIVISION_RE.search(q_norm)
    div_num_c = _match_concept(div_match.group(1)) if div_match else None
    div_den_c = _match_concept(div_match.group(2)) if div_match else None
    share = _share_direction(q_norm)
    direction_code = "division_direction_mismatch"
    if share is not None:
        div_num_c, div_den_c, direction_code = share

    cmp_years = re.search(r"\b(20[1-3]\d)\b[^.,;?\n]{0,40}\bso voi\b[^.,;?\n]{0,20}\b(20[1-3]\d)\b", q_norm)
    later_year, earlier_year = (
        (cmp_years.group(1), cmp_years.group(2)) if cmp_years else (None, None)
    )
    roe_order = _roe_pair_expected_order(q_norm)

    for step in response.plan.steps:
        if step.op in ("subtract", "diff_pp", "pct_change") and len(step.operands) == 2:
            left = by_id[step.operands[0]]
            right = by_id[step.operands[1]]
            if sub_left_c and sub_right_c and sub_left_c != sub_right_c:
                if _step_matches_concept(left, sub_right_c, by_id) and _step_matches_concept(
                    right, sub_left_c, by_id
                ):
                    issues.append(
                        VerificationIssue(
                            code="subtraction_direction_mismatch",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' ({step.op}) đang đảo chiều trừ: câu hỏi yêu cầu "
                                f"'{sub_left_c} - {sub_right_c}' nhưng operands=[{left.step_id}, {right.step_id}]."
                            ),
                        )
                    )
            if later_year and earlier_year and later_year > earlier_year and left.metric == right.metric:
                _, lp, _ = _step_signature(left, by_id)
                _, rp, _ = _step_signature(right, by_id)
                if lp and rp and earlier_year in lp and later_year in rp:
                    issues.append(
                        VerificationIssue(
                            code="subtraction_direction_mismatch",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' ({step.op}) đang lấy kỳ {earlier_year} ({left.step_id}) "
                                f"trừ/so với kỳ {later_year} ({right.step_id}); phải đặt {later_year} làm toán hạng đầu."
                            ),
                        )
                    )

        if step.op == "divide" and len(step.operands) == 2:
            num = by_id[step.operands[0]]
            den = by_id[step.operands[1]]
            if roe_order is not None and step.step_id == response.plan.output_step:
                for operand in (num, den):
                    issue = _check_roe_operand(operand, by_id)
                    if issue is not None:
                        issues.append(issue)
            num_c, den_c = _step_concept(num, by_id), _step_concept(den, by_id)
            appended_div_issue = False
            if div_num_c and div_den_c and div_num_c != div_den_c:
                if num_c == div_den_c and den_c == div_num_c:
                    issues.append(
                        VerificationIssue(
                            code=direction_code,
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' (divide) đang đảo tử số và mẫu số: câu hỏi yêu cầu "
                                f"'{div_num_c} / {div_den_c}' nhưng operands=[{num.step_id}, {den.step_id}]."
                            ),
                        )
                    )
                    appended_div_issue = True
            if (
                not appended_div_issue
                and den_c in _WHOLE_TO_PARTS.get(num_c or "", set())
                and not _TIMES_CUE_RE.search(q_norm)
                and _RATIO_CUE_RE.search(q_norm)
            ):
                issues.append(
                    VerificationIssue(
                        code="division_direction_mismatch",
                        step_id=step.step_id,
                        message=(
                            f"Bước '{step.step_id}' (divide) đang chia ngược tổng thể '{num_c}' ({num.step_id}) "
                            f"cho bộ phận '{den_c}' ({den.step_id}); để tính phần/tỷ trọng thuộc bộ phận, "
                            f"phải đặt bộ phận ở tử số và tổng thể ở mẫu số: operands=['{den.step_id}', '{num.step_id}']."
                        ),
                    )
                )
                appended_div_issue = True
            if not appended_div_issue and roe_order is not None:
                exp_num, exp_den = roe_order
                got_num = _roe_scope(num, by_id)
                got_den = _roe_scope(den, by_id)
                if got_num == exp_den and got_den == exp_num:
                    issues.append(
                        VerificationIssue(
                            code="roe_scope_order_mismatch",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' (divide) đang chia ngược hai ROE: câu hỏi lấy ROE '{exp_num}' "
                                f"chia cho ROE '{exp_den}' nên phải đặt '{den.step_id}' ở tử số và '{num.step_id}' ở mẫu số: "
                                f"operands=['{den.step_id}', '{num.step_id}']."
                            ),
                        )
                    )
    return issues


def _check_nci_profit(
    q_norm: str, plan: SubQueryPlan, by_id: dict[str, PlanStep], balances_requested: bool,
) -> VerificationIssue | None:
    """Check the profit component separately from balance-sheet NCI in a reconciliation."""
    if not _PROFIT_CUE_RE.search(q_norm):
        return None
    output = by_id[plan.output_step or ""]
    component = output
    if balances_requested and _NCI_BALANCE_CUE_RE.search(q_norm) and _CHANGE_CUE_RE.search(q_norm):
        if output.op == "subtract" and len(output.operands) == 2:
            right = by_id[output.operands[1]]
            profit = _step_concept(right, by_id)
            if profit == "npat_nci":
                return None
            if profit in {"npat", "npat_parent"}:
                component = right
    elif not _NCI_PROFIT_CUE_RE.search(q_norm) or balances_requested:
        return None
    elif any(_step_concept(step, by_id) == "npat_nci" for step in plan.steps):
        return None
    return VerificationIssue(
        code="metric_confusion",
        step_id=component.step_id,
        message=(
            f"Bước '{component.step_id}' phải dùng LNST của cổ đông không kiểm soát: "
            "tra 'npat' và 'npat_parent', rồi trừ theo thứ tự [npat_step, npat_parent_step]."
        ),
    )


def verify_c22_response(
    question: str,
    response: C22Response,
    *,
    known_tickers: set[str] | None = None,
) -> list[VerificationIssue]:
    """Đối chiếu kế hoạch ``C22Response`` với câu hỏi gốc (mã, kỳ, chiều trừ, tử/mẫu, đơn vị)."""
    issues: list[VerificationIssue] = []
    q_norm = _NCI_SCOPE_QUALIFIER_RE.sub("", _norm_vi(question))
    plan = response.plan

    mentioned_tickers = (
        {tok for tok in re.findall(r"\b[A-Z][A-Z0-9_]{1,11}\b", question.upper()) if tok in known_tickers}
        if known_tickers
        else set()
    )
    mentioned_years = set(_YEAR_RE.findall(question))

    roe_conflict = _has_roe_conflict(q_norm)
    if roe_conflict:
        cands = set(plan.candidates)
        if plan.kind != "clarify" or not ({"roe_ttm", "roe_total"}.issubset(cands) or "roe_basis" in cands):
            issues.append(
                VerificationIssue(
                    code="ownership_scope_conflict",
                    step_id=None,
                    message=(
                        "Câu hỏi vừa nêu cơ sở cổ đông mẹ vừa nêu toàn tập đoàn/lợi ích CĐKKS cho ROE: "
                        "phải trả kind='clarify' với candidates=['roe_ttm', 'roe_total'] hoặc 'roe_basis'."
                    ),
                )
            )

    if plan.kind == "clarify":
        if len(mentioned_tickers) == 1 and not plan.tickers:
            issues.append(
                VerificationIssue(
                    code="clarify_missing_context",
                    step_id=None,
                    message=(
                        f"Câu hỏi đã nêu rõ mã {next(iter(mentioned_tickers))}: kind='clarify' phải "
                        "giữ lại 'tickers' trong đầu ra."
                    ),
                )
            )
        if len(mentioned_years) == 1 and "period" not in plan.candidates and not plan.period:
            # Không bắt buộc nếu các ứng viên chính là danh sách kỳ cần chọn.
            if not all(_PERIOD_Q_RE.match(c) or c.upper().startswith(("FY", "9M", "6M", "3M")) for c in plan.candidates):
                issues.append(
                    VerificationIssue(
                        code="clarify_missing_context",
                        step_id=None,
                        message="Câu hỏi đã nêu năm/kỳ rõ ràng: kind='clarify' cần giữ trường 'period'.",
                    )
                )
        if (
            roe_conflict
            and len(mentioned_years) == 1
            and plan.period
            and _PERIOD_Q_RE.fullmatch(plan.period)
            and not _QUARTER_MENTION_RE.search(q_norm)
            and not _SUBANNUAL_CUE_RE.search(q_norm)
        ):
            year = next(iter(mentioned_years))
            issues.append(
                VerificationIssue(
                    code="clarify_period_mismatch",
                    step_id=None,
                    message=f"Câu hỏi chỉ nêu năm {year} và cần xác nhận phạm vi ROE. Giữ kind='clarify' và đặt period='FY{year}'.",
                )
            )
        return issues

    if plan.kind != "plan":
        return issues

    by_id = plan.step_map()
    has_lag_cue = any(
        cue in q_norm
        for cue in (
            "yoy",
            "cung ky",
            "so voi",
            "binh quan",
            "trung binh cong",
            "dau ky",
            "cuoi ky",
            "dau/cuoi",
            "dau cuoi",
            "dau, cuoi",
            "dau va cuoi",
            "dau den cuoi",
            "tu dau den cuoi",
            "dau nam",
            "truoc",
            "bien dong",
            "thay doi",
        )
    )
    output_step = by_id[plan.output_step or ""]
    compares_growth_rates = output_step.op in ("diff_pp", "subtract") and all(
        by_id[key].op == "pct_change" or by_id[key].change == "yoy"
        for key in output_step.operands
    )
    allowed_years = set(mentioned_years)
    if mentioned_years:
        min_year = min(int(y) for y in mentioned_years)
        has_pct_change = any(s.op == "pct_change" or s.change in ("yoy", "qoq") for s in plan.steps)
        if has_lag_cue or has_pct_change:
            allowed_years.add(str(min_year - 1))
            if len(mentioned_years) == 1 and compares_growth_rates and re.search(r"\btang\b", q_norm):
                allowed_years.add(str(min_year - 2))

    closing_balance = _CLOSING_BALANCE_RE.search(q_norm)
    negates_avg = bool(_AVG_NEGATION_RE.search(q_norm)) or (
        closing_balance is not None
        and not _AVERAGE_OR_OPENING_RE.search(q_norm)
        and not _NEGATED_BALANCE_RE.search(q_norm[:closing_balance.start()])
    )
    balances_requested = bool(
        _BALANCE_CUE_RE.search(q_norm)
        or (_NCI_BALANCE_CUE_RE.search(q_norm) and _CHANGE_CUE_RE.search(q_norm))
    )
    profit_only = bool(_PROFIT_CUE_RE.search(q_norm)) and not balances_requested

    for step in plan.steps:
        if step.op in LOOKUP_OPS:
            if known_tickers is not None:
                bad_tickers = [t for t in step.tickers if t not in known_tickers]
                if bad_tickers:
                    issues.append(
                        VerificationIssue(
                            code="unknown_ticker",
                            step_id=step.step_id,
                            message=f"Bước '{step.step_id}' dùng mã không thuộc danh mục: {bad_tickers}.",
                        )
                    )
            if mentioned_tickers and step.universe is None:
                extra_tickers = [t for t in step.tickers if t not in mentioned_tickers]
                if extra_tickers:
                    issues.append(
                        VerificationIssue(
                            code="ticker_not_in_question",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' dùng mã {extra_tickers} không xuất hiện trong câu hỏi "
                                f"({sorted(mentioned_tickers)})."
                            ),
                        )
                    )
            if allowed_years and step.period and step.period.lower() != "latest":
                y_match = _STEP_YEAR_RE.search(step.period)
                if y_match and y_match.group(1) not in allowed_years:
                    issues.append(
                        VerificationIssue(
                            code="period_not_in_question",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' chọn kỳ '{step.period}' (năm {y_match.group(1)}) "
                                f"không khớp năm nêu trong câu hỏi ({sorted(mentioned_years)})."
                            ),
                        )
                    )
            if step.metric == "nci" and profit_only:
                issues.append(
                    VerificationIssue(
                        code="metric_confusion",
                        step_id=step.step_id,
                        message=(
                            "'nci' là số dư trên Bảng cân đối (BS.NCI), KHÔNG phải lợi nhuận (IS). "
                            "Để tính LNST cổ đông không kiểm soát, hãy tra 'npat' và 'npat_parent' "
                            "rồi dùng op='subtract' [npat, npat_parent]."
                        ),
                    )
                )
            if (
                step.metric == "roe_ttm"
                and any(cue in q_norm for cue in ("roe toan bo", "roe toan tap doan", "roe hop nhat"))
                and not _PARENT_ROE_CUES.search(q_norm)
            ):
                issues.append(
                    VerificationIssue(
                        code="metric_confusion",
                        step_id=step.step_id,
                        message=(
                            "Câu hỏi yêu cầu 'ROE toàn bộ' (toàn tập đoàn), không dùng 'roe_ttm' (ROE cổ đông mẹ); "
                            "hãy dùng 'roe_total' hoặc tự tính npat / avg(equity_total)."
                        ),
                    )
                )
            if step.metric in ("roe_ttm", "roe_total", "roa_ttm") and negates_avg:
                issues.append(
                    VerificationIssue(
                        code="metric_confusion",
                        step_id=step.step_id,
                        message=(
                            f"Câu hỏi yêu cầu chia cho số dư cuối năm (không dùng bình quân), không dùng '{step.metric}' "
                            "(vốn dùng bình quân đầu/cuối năm); hãy tự tra LNST và số dư cuối năm rồi dùng op='divide'."
                        ),
                    )
                )
            if (
                step.metric == "npat_parent"
                and any(
                    cue in q_norm
                    for cue in (
                        "lnst toan bo",
                        "loi nhuan sau thue toan bo",
                        "lnst hop nhat",
                        "loi nhuan sau thue hop nhat",
                    )
                )
                and not any(
                    cue in q_norm
                    for cue in ("co dong me", "lnst me", "khong kiem soat", "cong ty me", "von me", "roe me")
                )
            ):
                issues.append(
                    VerificationIssue(
                        code="metric_confusion",
                        step_id=step.step_id,
                        message=(
                            "Câu hỏi yêu cầu 'LNST toàn bộ / hợp nhất' (`npat`), không phải LNST cổ đông mẹ "
                            "(`npat_parent`). Hãy đổi metric sang 'npat'."
                        ),
                    )
                )
            if (
                step.metric in ("equity_parent", "equity_total")
                and any(cue in q_norm for cue in ("lnst", "loi nhuan"))
                and not any(
                    cue in q_norm
                    for cue in ("von", "vcsh", "roe", "tai san", "no phai tra", "bang can doi", "khong kiem soat")
                )
            ):
                issues.append(
                    VerificationIssue(
                        code="metric_confusion",
                        step_id=step.step_id,
                        message=(
                            f"Câu hỏi chỉ hỏi về lợi nhuận (IS), không nhắc tới vốn chủ sở hữu trên bảng cân đối: "
                            f"không dùng '{step.metric}'. Hãy dùng 'npat' (LNST hợp nhất) hoặc 'npat_parent' (LNST cổ đông mẹ)."
                        ),
                    )
                )

        if step.op in CALC_OPS and len(step.operands) == 2:
            for op_id in step.operands:
                dep = by_id[op_id]
                if dep.op in ("rank", "screen") or dep.universe is not None or len(dep.tickers) > 1:
                    issues.append(
                        VerificationIssue(
                            code="table_operand_not_allowed",
                            step_id=step.step_id,
                            message=(
                                f"Bước '{step.step_id}' ({step.op}) không thể dùng bước trả bảng nhiều mã '{op_id}' "
                                "làm toán hạng; phép tính chỉ nhận kết quả đơn lẻ (op='lookup' 1 mã)."
                            ),
                        )
                    )

        if (
            step.op == "subtract"
            and len(step.operands) == 2
            and by_id[step.operands[0]].metric == "equity_parent"
            and by_id[step.operands[1]].metric == "nci"
        ):
            left_step = by_id[step.operands[0]]
            right_step = by_id[step.operands[1]]
            issues.append(
                VerificationIssue(
                    code="metric_confusion",
                    step_id=left_step.step_id,
                    message=(
                        f"Bước '{left_step.step_id}' đang tra 'equity_parent' rồi trừ '{right_step.step_id}' ('nci') "
                        f"tại '{step.step_id}': 'equity_parent' đã loại trừ NCI rồi. "
                        f"CHỈ đổi metric ở bước '{left_step.step_id}' từ 'equity_parent' thành 'equity_total' "
                        f"và GIỮ NGUYÊN các bước '{right_step.step_id}' và '{step.step_id}'."
                    ),
                )
            )

        if (
            step.op in ("add", "subtract", "avg", "divide", "pct_change", "diff_pp")
            and len(step.operands) == 2
            and step.operands[0] == step.operands[1]
        ):
            issues.append(
                VerificationIssue(
                    code="duplicate_operands",
                    step_id=step.step_id,
                    message=(
                        f"Bước '{step.step_id}' ({step.op}) đang lặp cùng một toán hạng "
                        f"[{step.operands[0]}, {step.operands[0]}]. Nếu tính bình quân đầu/cuối năm YYYY, "
                        "phải tra hai kỳ 'FY<YYYY>' và 'FY<YYYY-1>' rồi dùng op='avg'."
                    ),
                )
            )

        if step.op in ("add", "subtract", "avg", "pct_change", "diff_pp") and len(step.operands) == 2:
            ua = _infer_static_unit(by_id[step.operands[0]], by_id)
            ub = _infer_static_unit(by_id[step.operands[1]], by_id)
            if ua and ub and ua != ub:
                issues.append(
                    VerificationIssue(
                        code="unit_mismatch",
                        step_id=step.step_id,
                        message=(
                            f"Bước '{step.step_id}' ({step.op}) ghép hai toán hạng khác đơn vị: "
                            f"{step.operands[0]} ({ua}) và {step.operands[1]} ({ub})."
                        ),
                    )
                )
            if step.op == "diff_pp" and ((ua and ua != "ratio") or (ub and ub != "ratio")):
                issues.append(
                    VerificationIssue(
                        code="unit_mismatch",
                        step_id=step.step_id,
                        message=f"Phép 'diff_pp' tại '{step.step_id}' chỉ áp dụng cho toán hạng đơn vị 'ratio'.",
                    )
                )

    issues.extend(_check_windows(q_norm, plan, by_id))
    issues.extend(_check_directions(q_norm, response, by_id))
    issues.extend(_check_profit_ratio(q_norm, plan, by_id))

    if not (profit_only and any(step.metric == "nci" for step in plan.steps)):
        nci_issue = _check_nci_profit(q_norm, plan, by_id, balances_requested)
        if nci_issue:
            issues.append(nci_issue)

    if len(plan.steps) >= 2 and plan.output_step and plan.output_step in by_id:
        reachable: set[str] = set()
        stack = [plan.output_step]
        while stack:
            cur = stack.pop()
            if cur in reachable or cur not in by_id:
                continue
            reachable.add(cur)
            cur_step = by_id[cur]
            for dep in (*cur_step.operands, *cur_step.depends_on):
                if dep not in reachable:
                    stack.append(dep)
        unused = [s.step_id for s in plan.steps if s.step_id not in reachable]
        if unused:
            issues.append(
                VerificationIssue(
                    code="unused_steps",
                    step_id=plan.output_step,
                    message=(
                        f"Các bước {unused} không được nối vào bước đầu ra '{plan.output_step}': "
                        "hãy XÓA các bước tra cứu dư thừa (vd nếu đã tra trực tiếp 'equity_parent') "
                        "HOẶC nối chúng bằng bước tính toán ghép (subtract/divide/pct_change/diff_pp/add/avg) "
                        "và cập nhật output_step."
                    ),
                )
            )

    if (
        "binh quan" in q_norm
        and not negates_avg
        and not any(s.op == "avg" for s in plan.steps)
        and not any(s.metric in ("roe_ttm", "roe_total", "roa_ttm") for s in plan.steps)
    ):
        issues.append(
            VerificationIssue(
                code="missing_avg_step",
                step_id=plan.output_step,
                message=(
                    "Câu hỏi yêu cầu số dư 'bình quân' đầu và cuối năm: hãy tra kỳ cuối năm YYYY ('FY<YYYY>') "
                    "và cuối năm trước ('FY<YYYY-1>'), rồi dùng op='avg' (không dùng add cùng một kỳ)."
                ),
            )
        )

    if (
        len(mentioned_years) >= 2
        and not any(s.change in ("yoy", "qoq") for s in plan.steps)
        and not any(s.period and s.period.lower() == "latest" for s in plan.steps)
    ):
        used_years = {
            m.group(1)
            for s in plan.steps
            if s.op in LOOKUP_OPS and s.period
            for m in (_STEP_YEAR_RE.search(s.period),)
            if m is not None
        }
        missing_years = sorted(y for y in mentioned_years if y not in used_years)
        if missing_years:
            issues.append(
                VerificationIssue(
                    code="missing_mentioned_year",
                    step_id=plan.output_step,
                    message=(
                        f"Câu hỏi nêu các năm {sorted(mentioned_years)}, nhưng kế hoạch chưa tra dữ liệu "
                        f"cho năm {missing_years}. Hãy bổ sung bước lookup cho đủ các năm được hỏi."
                    ),
                )
            )

    if plan.output_step and plan.output_step in by_id:
        out_step = by_id[plan.output_step]
        inferred_out_unit = _infer_output_unit(plan, by_id)
        asks_pp = "diem phan tram" in q_norm or "diem %" in q_norm
        if asks_pp and inferred_out_unit == "ratio":
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        "Câu hỏi yêu cầu 'điểm phần trăm' (đơn vị 'pp'), nhưng bước đầu ra "
                        f"'{out_step.step_id}' đang là '{out_step.op}' / đơn vị '{inferred_out_unit}'."
                    ),
                )
            )
        asks_times = bool(_TIMES_CUE_RE.search(q_norm))
        asks_vnd = bool(_VND_CUE_RE.search(q_norm)) and not asks_pp and not asks_times
        asks_ratio = (
            "vnd" not in q_norm
            and not asks_pp
            and not asks_times
            and bool(_RATIO_CUE_RE.search(q_norm))
        )
        implicit_ratio = (
            inferred_out_unit == "times"
            and not (asks_times or asks_pp or asks_vnd)
            and out_step.op == "divide"
            and _roe_pair_expected_order(q_norm) is None
            and (division := _DIVISION_RE.search(q_norm))
            and all(_match_concept(operand) for operand in division.groups())
        )
        if asks_vnd and inferred_out_unit and inferred_out_unit != "VND":
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        f"Câu hỏi yêu cầu đơn vị 'VND', nhưng bước đầu ra '{out_step.step_id}' "
                        f"({out_step.op}) đang trả đơn vị '{inferred_out_unit}'. "
                        "Hãy bỏ phép chia/tỷ lệ thừa hoặc đổi bước đầu ra về bước đơn vị 'VND'."
                    ),
                )
            )
        if asks_times and inferred_out_unit != "times":
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        "Câu hỏi yêu cầu số lần ('gấp/bằng bao nhiêu lần', đơn vị 'times'), "
                        "hãy đặt unit='times' ở bước divide cuối và output_unit='times'."
                    ),
                )
            )
        if response.decomposition.expected_unit in ("ratio", "pp", "times") and inferred_out_unit == "VND":
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        f"decomposition.expected_unit='{response.decomposition.expected_unit}' nhưng bước đầu ra "
                        f"'{out_step.step_id}' trả đơn vị 'VND'. Hãy thêm bước tính tỷ lệ/biến động "
                        "(divide, pct_change, diff_pp) và cập nhật output_step."
                    ),
                )
            )
        elif (asks_ratio and inferred_out_unit in ("VND", "times")) or implicit_ratio:
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        f"Câu hỏi yêu cầu tỷ lệ/tăng trưởng (đơn vị 'ratio'), nhưng bước đầu ra "
                        f"'{out_step.step_id}' đang trả '{inferred_out_unit}'. "
                        "Hãy kiểm tra phép chia/tăng trưởng và đặt đơn vị đầu ra là 'ratio'."
                    ),
                )
            )
        # Kế hoạch tự mâu thuẫn: khai một đơn vị, tính ra đơn vị khác. Bỏ qua khi kết quả đã đúng
        # đơn vị câu hỏi yêu cầu (chỉ khai nhầm nhãn) hoặc khi đã có lỗi đơn vị ở bước này.
        asked = "pp" if asks_pp else "times" if asks_times else "VND" if asks_vnd else "ratio" if asks_ratio else None
        if (
            plan.output_unit
            and inferred_out_unit
            and plan.output_unit != inferred_out_unit
            and inferred_out_unit != asked
            and not any(i.code == "unit_mismatch" and i.step_id == out_step.step_id for i in issues)
        ):
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        f"plan.output_unit='{plan.output_unit}' nhưng bước đầu ra '{out_step.step_id}' "
                        f"({out_step.op}) trả đơn vị '{inferred_out_unit}'. Hãy sửa phép tính hoặc output_unit."
                    ),
                )
            )
    return issues
