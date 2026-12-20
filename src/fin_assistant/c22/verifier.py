"""Trình kiểm tra trước thực thi (Pre-execution Verifier) cho kế hoạch ``c-query-2.2``."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from ..semantic.catalog import METRICS
from .schema import CALC_OPS, C22_EXTRA_METRICS, LOOKUP_OPS, C22Response, PlanStep, SubQueryPlan, calc_unit

_YEAR_RE = re.compile(r"\b(20[1-3]\d)\b")
_QUARTER_RE = re.compile(r"\b(?:q|quy\s*)([1-4])\s*[/\-]?\s*(20[1-3]\d)?\b")
_YTD_PHRASE_RE = re.compile(r"\bluy ke\s*(3|6|9|12)\s*thang\b")
_Q_ONLY_PHRASE_RE = re.compile(r"\b(?:rieng\s*(?:q|quy)\s*[1-4]|(?:q|quy)\s*[1-4]\s*rieng)\b")
_TIMES_CUE_RE = re.compile(r"\b(?:gap|bang)\s+(?:may|bao nhieu)\s+lan\b")
_STEP_YEAR_RE = re.compile(r"(20[1-3]\d)")
_PERIOD_YTD_RE = re.compile(r"^(?:3|6|9|12)M20\d{2}$", re.IGNORECASE)
_PERIOD_Q_RE = re.compile(r"^20\d{2}Q[1-4]$", re.IGNORECASE)
_PARENT_ROE_CUES = re.compile(r"\b(co dong me|cong ty me|von me|cua me|roe me|lnst me)\b")
_TOTAL_ROE_CUES = re.compile(
    r"\b(toan tap doan|hop nhat toan bo|roe toan bo|lnst toan bo|tong von|von tong|loi ich co dong khong kiem soat|tong lnst)\b"
)

_METRIC_ALIASES: dict[str, tuple[str, ...]] = {
    "net_revenue": ("doanh thu thuan", "net_revenue"),
    "gross_profit": ("loi nhuan gop", "lai gop", "gross_profit"),
    "npat": ("loi nhuan sau thue toan tap doan", "lnst toan bo", "lnst hop nhat", "loi nhuan sau thue", "npat"),
    "npat_parent": ("loi nhuan sau thue co dong me", "lnst co dong me", "lnst cua co dong me", "lnst me", "npat_parent"),
    "total_assets": ("tong tai san", "total_assets"),
    "total_liabilities": ("tong no", "no phai tra", "total_liabilities"),
    "equity_total": ("tong von chu so huu", "tong vcsh", "von chu hop nhat", "tong von chu", "von chu so huu", "equity_total"),
    "nci": ("loi ich co dong khong kiem soat", "loi ich khong kiem soat", "nci"),
    "equity_parent": ("von chu so huu co dong me", "vcsh co dong me", "equity_parent"),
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


def _has_roe_conflict(q_norm: str) -> bool:
    if "roe" not in q_norm or "khong gom" in q_norm:
        return False
    if any(
        cue in q_norm
        for cue in ("muon ca hai pham vi", "ca hai pham vi", "gap may lan", "gap bao nhieu lan")
    ):
        return False
    return bool(_PARENT_ROE_CUES.search(q_norm) and _TOTAL_ROE_CUES.search(q_norm))


def _check_directions(
    q_norm: str,
    response: C22Response,
    by_id: dict[str, PlanStep],
) -> list[VerificationIssue]:
    issues: list[VerificationIssue] = []

    sub_match = re.search(r"([a-z0-9_ ]{3,60}?)\s+tru\s+(?:di\s+)?([a-z0-9_ ]{3,60})", q_norm)
    sub_left_c = _match_concept(sub_match.group(1)) if sub_match else None
    sub_right_c = _match_concept(sub_match.group(2)) if sub_match else None

    div_match = re.search(
        r"([a-z0-9_ ]{3,60}?)\s+(?:chiem bao nhieu phan tram|chia cho|tren)\s+([a-z0-9_ ]{3,60})",
        q_norm,
    )
    if not div_match:
        ratio_match = re.search(r"ty le\s+([a-z0-9_ ]{3,60}?)\s+tren\s+([a-z0-9_ ]{3,60})", q_norm)
        div_match = ratio_match
    div_num_c = _match_concept(div_match.group(1)) if div_match else None
    div_den_c = _match_concept(div_match.group(2)) if div_match else None

    cmp_years = re.search(r"\b(20[1-3]\d)\b[^.,;?\n]{0,40}\bso voi\b[^.,;?\n]{0,20}\b(20[1-3]\d)\b", q_norm)
    later_year, earlier_year = (
        (cmp_years.group(1), cmp_years.group(2)) if cmp_years else (None, None)
    )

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

        if step.op == "divide" and len(step.operands) == 2 and div_num_c and div_den_c and div_num_c != div_den_c:
            num = by_id[step.operands[0]]
            den = by_id[step.operands[1]]
            if _step_matches_concept(num, div_den_c, by_id) and _step_matches_concept(
                den, div_num_c, by_id
            ):
                issues.append(
                    VerificationIssue(
                        code="division_direction_mismatch",
                        step_id=step.step_id,
                        message=(
                            f"Bước '{step.step_id}' (divide) đang đảo tử số và mẫu số: câu hỏi yêu cầu "
                            f"'{div_num_c} / {div_den_c}' nhưng operands=[{num.step_id}, {den.step_id}]."
                        ),
                    )
                )
    return issues


def verify_c22_response(
    question: str,
    response: C22Response,
    *,
    known_tickers: set[str] | None = None,
) -> list[VerificationIssue]:
    """Đối chiếu kế hoạch ``C22Response`` với câu hỏi gốc (mã, kỳ, chiều trừ, tử/mẫu, đơn vị)."""
    issues: list[VerificationIssue] = []
    q_norm = _norm_vi(question)
    plan = response.plan

    mentioned_tickers = (
        {tok for tok in re.findall(r"\b[A-Z][A-Z0-9_]{1,11}\b", question.upper()) if tok in known_tickers}
        if known_tickers
        else set()
    )
    mentioned_years = set(_YEAR_RE.findall(question))

    if _has_roe_conflict(q_norm):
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
            "dau ky",
            "cuoi ky",
            "dau/cuoi",
            "dau cuoi",
            "dau va cuoi",
            "dau den cuoi",
            "tu dau den cuoi",
            "dau nam",
            "truoc",
            "bien dong",
        )
    )
    has_accel_cue = any(
        cue in q_norm
        for cue in (
            "cao hon muc tang truong",
            "tang toc",
            "gia toc",
            "moi nam so voi nam lien truoc",
        )
    )
    allowed_years = set(mentioned_years)
    if mentioned_years and has_lag_cue:
        min_year = min(int(y) for y in mentioned_years)
        allowed_years.add(str(min_year - 1))
        if has_accel_cue:
            allowed_years.add(str(min_year - 2))

    ask_quarter_only = bool(_Q_ONLY_PHRASE_RE.search(q_norm))
    ask_ytd = bool(_YTD_PHRASE_RE.search(q_norm))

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
            if step.period:
                if ask_quarter_only and not ask_ytd and _PERIOD_YTD_RE.match(step.period):
                    issues.append(
                        VerificationIssue(
                            code="quarter_vs_ytd_mismatch",
                            step_id=step.step_id,
                            message=(
                                f"Câu hỏi yêu cầu quý đơn lẻ nhưng bước '{step.step_id}' chọn kỳ lũy kế '{step.period}'."
                            ),
                        )
                    )
                if ask_ytd and not ask_quarter_only and _PERIOD_Q_RE.match(step.period):
                    issues.append(
                        VerificationIssue(
                            code="quarter_vs_ytd_mismatch",
                            step_id=step.step_id,
                            message=(
                                f"Câu hỏi yêu cầu lũy kế nhưng bước '{step.step_id}' chọn quý đơn lẻ '{step.period}'."
                            ),
                        )
                    )
            if (
                step.metric == "nci"
                and ("lnst" in q_norm or "loi nhuan" in q_norm)
                and "khong kiem soat" in q_norm
                and not any(cue in q_norm for cue in ("bang can doi", "von chu", "vcsh", "tai san"))
            ):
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

    issues.extend(_check_directions(q_norm, response, by_id))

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
        and "thay vi binh quan" not in q_norm
        and "khong dung binh quan" not in q_norm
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
        asks_ratio = (
            "vnd" not in q_norm
            and not asks_pp
            and not asks_times
            and any(
                cue in q_norm
                for cue in (
                    "toc do tang",
                    "tang truong",
                    "ty le",
                    "ty trong",
                    "bao nhieu phan",
                    "chiem bao nhieu phan tram",
                )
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
        elif asks_ratio and inferred_out_unit == "VND":
            issues.append(
                VerificationIssue(
                    code="unit_mismatch",
                    step_id=out_step.step_id,
                    message=(
                        f"Câu hỏi yêu cầu tỷ lệ/tăng trưởng (đơn vị 'ratio'), nhưng bước đầu ra "
                        f"'{out_step.step_id}' đang trả 'VND'. Hãy thêm bước 'divide' hoặc 'pct_change' "
                        "và cập nhật output_step."
                    ),
                )
            )
        # Kế hoạch tự mâu thuẫn: khai một đơn vị, tính ra đơn vị khác. Bỏ qua khi kết quả đã đúng
        # đơn vị câu hỏi yêu cầu (chỉ khai nhầm nhãn) hoặc khi đã có lỗi đơn vị ở bước này.
        asked = "pp" if asks_pp else "times" if asks_times else "ratio" if asks_ratio else None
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
