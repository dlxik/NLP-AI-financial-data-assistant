"""Ngôn ngữ truy vấn của Phương pháp C (``c-query-1.0``) và bộ chuyển sang :class:`~fin_assistant.semantic.Query`.

LLM của C không viết code, không tính số: nó chỉ trả **một** JSON object thuộc một trong ba loại

``{"kind": "query", ...}``
    Truy vấn tới thư viện chỉ số. Trường: ``op`` (lookup | rank | screen), ``metric`` (mã danh mục),
    ``tickers`` hoặc ``universe``, ``period`` (nhãn kỳ, xem dưới), ``change`` (null | yoy | qoq),
    ``change_unit`` (pct | pp | vnd; bỏ trống = pct cho chỉ số tiền, pp cho tỷ lệ), ``order``,
    ``top_n``, ``cmp``, ``threshold``, ``assumptions``.
``{"kind": "clarify", "metric": ..., "candidates": [...], "reason": ...}``
    Câu hỏi mơ hồ thật sự — hỏi lại một lượt, ứng viên thuộc từ vựng cố định (:data:`CLARIFY_TOKENS`,
    mã chỉ số, nhãn kỳ).
``{"kind": "unsupported", "category": ..., "reason": ...}``
    Câu hỏi nằm ngoài ngôn ngữ — **ghi nhận** là "C không biểu đạt được" (Đề cương mục 6.2), không ép
    vào truy vấn gần đúng.

Nhãn kỳ dùng **cùng từ vựng với Output Contract và Gold** (``semantic.labels``): ``latest``,
``2024Q3`` (quý đơn lẻ), ``FY2024`` (cả năm), ``9M2024`` / ``6M2024`` / ``3M2024`` (lũy kế),
``TTM@2024-12-31`` (4 quý), ``2024-09-30`` (số dư cuối quý). Cửa sổ thời gian vì vậy nằm ở kỳ, không
nằm ở tên chỉ số — cùng quy ước giúp người gán nhãn viết truy vấn chuẩn (bộ chạy chẩn đoán) mà không cần
học cú pháp ``transform`` nội bộ.

Bộ chuyển **nghiêm**: kết hợp kỳ/chỉ số/phép so sánh mà thư viện không định nghĩa (vd % tăng trưởng của
một tỷ lệ, lũy kế của số dư, so sánh QoQ của số lũy kế) bị từ chối với ``category`` rõ ràng, không tự
sửa thành phép gần nghĩa.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from ..semantic.api import UNIVERSES
from ..semantic.catalog import METRICS, STOCK, WINDOW_Q, WINDOW_TTM, WINDOW_YTD
from ..semantic.periods import LATEST, Period
from ..semantic.query import OPS, Query, QueryError
from ..semantic.rules import SCREEN_OPS

C_LANGUAGE_VERSION = "c-query-1.0"
KINDS = ("query", "clarify", "unsupported")
CHANGES = ("yoy", "qoq")
CHANGE_UNITS = ("pct", "pp", "vnd")

# Loại câu không biểu đạt được — dùng chung cho LLM (kind=unsupported) và lỗi của bộ chuyển.
UNSUPPORTED_CATEGORIES: dict[str, str] = {
    "metric_outside_catalog": "chỉ số / định nghĩa không có trong danh mục 14 chỉ số",
    "multi_metric": "nhiều chỉ số trong một câu, hoặc phép toán giữa các chỉ số (cộng, trừ, chia)",
    "custom_arithmetic": "phép tính tự do trên số (tỷ trọng, trung bình, tổng nhiều mã, % thay đổi của tỷ lệ…)",
    "period_outside_language": "kỳ không biểu diễn được (nhiều kỳ không quy về YoY/QoQ, ngày giữa quý, khoảng tùy ý)",
    "transform_outside_language": "phép biến đổi không định nghĩa cho chỉ số (vd lũy kế của số dư, QoQ của lũy kế)",
    "operation_outside_language": "phép không thuộc lookup/rank/screen (vd lọc nhiều điều kiện, xếp hạng theo hai tiêu chí)",
    "non_data_question": "không phải câu hỏi số liệu (tư vấn đầu tư, dự báo, giải thích khái niệm)",
    "out_of_scope_entity": "đối tượng ngoài phạm vi dữ liệu không nêu được bằng mã (vd 'các công ty thép')",
}

# Ứng viên làm rõ không phải mã chỉ số / nhãn kỳ (khớp từ vựng Gold của TV4).
CLARIFY_TOKENS = frozenset({"absolute_VND", "relative_ratio", "period", "roe_basis"})

_FY = re.compile(r"^FY(?P<y>\d{4})$", re.I)
_YTD = re.compile(r"^(?P<m>3|6|9|12)M(?P<y>\d{4})$", re.I)
_TTM = re.compile(r"^TTM@(?P<d>\d{4}-\d{2}-\d{2})$", re.I)
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class CLanguageError(ValueError):
    """JSON của C không thuộc ngôn ngữ ``c-query-1.0``.

    ``category`` ∈ :data:`UNSUPPORTED_CATEGORIES` khi lỗi chứng tỏ câu hỏi nằm ngoài ngôn ngữ
    (vd kỳ không biểu diễn được); ``"malformed"`` khi chỉ là JSON sai hình thức (thiếu trường, sai kiểu).
    """

    def __init__(self, message: str, category: str = "malformed") -> None:
        super().__init__(message)
        self.category = category


@dataclass(frozen=True)
class CRequest:
    """Yêu cầu đã kiểm tra: truy vấn chạy được, ghép nhiều bước, hỏi làm rõ, hoặc không biểu đạt được."""

    kind: str
    query: Query | None = None
    metric: str | None = None
    period: str | None = None
    candidates: tuple[str, ...] = ()
    reason: str | None = None
    category: str | None = None
    tickers: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    compose: dict[str, Any] | None = None
    post_rank: dict[str, Any] | None = None
    base_period: str | None = None
    change_unit: str | None = None
    source: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "language": self.source.get("_language", C_LANGUAGE_VERSION),
            "kind": self.kind,
            "query": self.query.to_dict() if self.query else None,
            "metric": self.metric,
            "period": self.period,
            "candidates": list(self.candidates),
            "reason": self.reason,
            "category": self.category,
            "tickers": list(self.tickers),
            "assumptions": list(self.assumptions),
        }
        if self.compose is not None:
            out["compose"] = {key: operand.to_dict() for key, operand in self.compose.items()}
        if self.post_rank is not None:
            out["post_rank"] = self.post_rank
        if self.base_period is not None:
            out["base_period"] = self.base_period
        return out


# ---------------------------------------------------------------------------
# Kỳ
# ---------------------------------------------------------------------------
def _quarter_of_date(text: str) -> Period:
    try:
        d = date.fromisoformat(text)
    except ValueError:
        raise CLanguageError(f"ngày không hợp lệ: {text!r}") from None
    p = Period(d.year, (d.month - 1) // 3 + 1)
    if p.end_date() != d:
        raise CLanguageError(f"{text}: chỉ nhận ngày cuối quý", "period_outside_language")
    return p


def resolve_period(metric: str, label: str | None) -> tuple[str, str]:
    """Nhãn kỳ (từ vựng Output Contract) → ``(period Query, cửa sổ)`` cho chỉ số ``metric``.

    >>> resolve_period("net_revenue", "FY2024")
    ('2024Q4', 'ytd')
    >>> resolve_period("roe_ttm", "TTM@2024-12-31")
    ('2024Q4', 'q')
    """
    mdef = METRICS[metric]
    kind = mdef.kind
    flowish = kind in ("flow", "ratio_window")
    text = (label or LATEST).strip()
    if text.lower() == LATEST:
        return LATEST, WINDOW_Q

    if m := _FY.match(text):
        p = Period(int(m.group("y")), 4)
        return str(p), WINDOW_YTD if flowish else WINDOW_Q
    if m := _YTD.match(text):
        months = int(m.group("m"))
        p = Period(int(m.group("y")), months // 3)
        if not flowish:
            raise CLanguageError(f"{metric!r} không có số lũy kế ({text})", "transform_outside_language")
        return str(p), WINDOW_YTD
    if m := _TTM.match(text):
        p = _quarter_of_date(m.group("d"))
        if flowish:
            return str(p), WINDOW_TTM
        if kind == "ratio_ttm":
            return str(p), WINDOW_Q
        raise CLanguageError(f"{metric!r} là số dư, không có TTM ({text})", "transform_outside_language")
    if _DATE.match(text):
        p = _quarter_of_date(text)
        if kind in (STOCK, "ratio_stock", "ratio_ttm"):
            return str(p), WINDOW_Q
        raise CLanguageError(
            f"{metric!r} là chỉ tiêu dòng tiền/kết quả: dùng nhãn quý/FY/9M/TTM thay cho ngày {text}",
            "period_outside_language",
        )
    try:
        p = Period.parse(text)
    except ValueError:
        raise CLanguageError(f"nhãn kỳ không thuộc ngôn ngữ: {text!r}", "period_outside_language") from None
    return str(p), WINDOW_Q


def build_transform(metric: str, window: str, change: str | None, change_unit: str | None) -> str | None:
    """Ghép cửa sổ + phép so sánh thành chuỗi ``transform`` của thư viện."""
    unit = METRICS[metric].unit
    parts = [window] if window != WINDOW_Q else []
    if change is None:
        if change_unit is not None:
            raise CLanguageError("'change_unit' chỉ dùng khi có 'change'")
        return "_".join(parts) or None
    if change not in CHANGES:
        raise CLanguageError(f"change phải thuộc {CHANGES}, nhận {change!r}")
    if change_unit is None:
        change_unit = "pp" if unit == "ratio" else "pct"
    if change_unit not in CHANGE_UNITS:
        raise CLanguageError(f"change_unit phải thuộc {CHANGE_UNITS}, nhận {change_unit!r}")
    if unit == "times":
        raise CLanguageError(f"{metric!r} (số lần) không có phép so sánh kỳ", "transform_outside_language")
    if unit == "ratio" and change_unit != "pp":
        raise CLanguageError(
            f"{metric!r} là tỷ lệ: chỉ so sánh bằng điểm % (pp); % thay đổi của tỷ lệ không có trong thư viện",
            "custom_arithmetic",
        )
    if unit == "VND" and change_unit == "pp":
        raise CLanguageError(f"{metric!r} là giá trị tiền: dùng pct hoặc vnd, không dùng pp")
    if window == WINDOW_YTD and change == "qoq":
        raise CLanguageError("số lũy kế chỉ so với cùng kỳ năm trước (yoy)", "transform_outside_language")
    parts.append(change)
    if change_unit == "pp":
        parts.append("pp")
    elif change_unit == "vnd":
        parts.append("delta")
    return "_".join(parts)


# ---------------------------------------------------------------------------
# Phân tích JSON
# ---------------------------------------------------------------------------
_QUERY_FIELDS = frozenset({
    "kind", "op", "metric", "tickers", "ticker", "universe", "period", "change", "change_unit",
    "order", "top_n", "cmp", "threshold", "assumptions",
})
_LEGACY_FIELDS = frozenset(Query.__dataclass_fields__)  # truy vấn ``Query`` thô (có ``transform``)


def _metric(raw: Any) -> str:
    if not isinstance(raw, str) or not raw:
        raise CLanguageError("thiếu 'metric'")
    if raw not in METRICS:
        raise CLanguageError(f"chỉ số không có trong danh mục: {raw!r}", "metric_outside_catalog")
    return raw


def _str_list(raw: Any, name: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list) or not all(isinstance(x, str) and x.strip() for x in raw):
        raise CLanguageError(f"'{name}' phải là danh sách chuỗi")
    return tuple(x.strip() for x in raw)


def _parse_query(obj: dict[str, Any], as_of: str | None) -> CRequest:
    obj = {k: v for k, v in obj.items() if v is not None}  # null = bỏ trống
    if obj.get("op", "lookup") != "rank" and obj.get("order") == "desc":
        obj.pop("order")  # giá trị mặc định LLM hay điền sẵn — không đổi nghĩa
    unknown = set(obj) - _QUERY_FIELDS
    if unknown:
        raise CLanguageError(f"trường không thuộc ngôn ngữ: {sorted(unknown)}")
    op = obj.get("op", "lookup")
    if op not in OPS:
        raise CLanguageError(f"op phải thuộc {OPS}, nhận {op!r}", "operation_outside_language")
    metric = _metric(obj.get("metric"))
    tickers = tuple(t.upper() for t in _str_list(obj.get("tickers"), "tickers") + _str_list(obj.get("ticker"), "ticker"))
    tickers = tuple(dict.fromkeys(tickers))
    universe = obj.get("universe")
    if universe is not None and universe not in UNIVERSES:
        raise CLanguageError(f"universe phải thuộc {UNIVERSES}", "out_of_scope_entity")
    if tickers and universe is not None:
        raise CLanguageError("chỉ dùng một trong 'tickers' hoặc 'universe'")
    period, window = resolve_period(metric, obj.get("period"))
    transform = build_transform(metric, window, obj.get("change"), obj.get("change_unit"))
    assumptions = _str_list(obj.get("assumptions"), "assumptions")
    top_n = obj.get("top_n")
    threshold = obj.get("threshold")
    if op == "screen" and (obj.get("cmp") not in SCREEN_OPS or not isinstance(threshold, (int, float))
                           or isinstance(threshold, bool)):
        raise CLanguageError(f"screen cần 'cmp' thuộc {sorted(SCREEN_OPS)} và 'threshold' là số")
    if op != "screen" and (obj.get("cmp") is not None or threshold is not None):
        raise CLanguageError("'cmp'/'threshold' chỉ dùng với op=screen")
    if op != "rank" and (top_n is not None or "order" in obj):
        raise CLanguageError("'order'/'top_n' chỉ dùng với op=rank")
    return _to_request(dict(
        op=op, metric=metric, tickers=tickers, universe=universe, period=period,
        transform=transform, order=obj.get("order", "desc"), top_n=top_n, cmp=obj.get("cmp"),
        threshold=float(threshold) if threshold is not None else None, as_of=as_of,
        assumptions=assumptions,
    ), obj)


def _to_request(fields: dict[str, Any], source: dict[str, Any]) -> CRequest:
    try:
        query = Query(**fields)
        query.validate()
    except QueryError as exc:
        raise CLanguageError(str(exc)) from None
    except TypeError as exc:
        raise CLanguageError(f"truy vấn sai kiểu: {exc}") from None
    return CRequest("query", query=query, metric=query.metric, assumptions=tuple(query.assumptions), source=source)


def _parse_legacy(obj: dict[str, Any], as_of: str | None) -> CRequest:
    """Truy vấn ``Query`` thô (``transform`` theo cú pháp thư viện) — giữ tương thích với B0/TV3."""
    data = dict(obj)
    if data.get("as_of") is None:
        data["as_of"] = as_of
    try:
        query = Query.from_dict(data)
    except QueryError as exc:
        category = "metric_outside_catalog" if "danh mục" in str(exc) else "malformed"
        raise CLanguageError(str(exc), category) from None
    except TypeError as exc:
        raise CLanguageError(f"truy vấn sai kiểu: {exc}") from None
    return CRequest("query", query=query, metric=query.metric, assumptions=tuple(query.assumptions), source=obj)


def _normalize_clarify_period(raw: Any) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str) or not raw.strip():
        raise CLanguageError("'period' trong clarify phải là chuỗi nhãn kỳ")
    text = raw.strip()
    if text.lower() == LATEST:
        return None
    if m := _FY.match(text):
        return f"FY{m.group('y')}"
    if m := _YTD.match(text):
        months = int(m.group("m"))
        return f"FY{m.group('y')}" if months == 12 else f"{months}M{m.group('y')}"
    if m := _TTM.match(text):
        _quarter_of_date(m.group("d"))
        return f"TTM@{m.group('d')}"
    if _DATE.match(text):
        _quarter_of_date(text)
        return text
    if re.match(r"^\d{4}$", text):
        return text
    try:
        return str(Period.parse(text))
    except ValueError:
        raise CLanguageError(f"nhãn kỳ không thuộc ngôn ngữ: {text!r}", "period_outside_language") from None


def _candidate_ok(token: str) -> bool:
    if token in CLARIFY_TOKENS or token in METRICS:
        return True
    return bool(_FY.match(token) or _YTD.match(token) or _TTM.match(token) or _DATE.match(token)
                or re.match(r"^\d{4}Q[1-4]$", token))


def parse_request(obj: Any, *, as_of: str | None = None) -> CRequest:
    """JSON (dict) của LLM / người gán nhãn → :class:`CRequest`. Lỗi → :class:`CLanguageError`."""
    if not isinstance(obj, dict):
        raise CLanguageError("phải là một JSON object")
    kind = obj.get("kind")
    if kind is None and "transform" in obj:
        return _parse_legacy(obj, as_of)
    if kind is None and "op" in obj:
        kind = "query"
    if kind not in KINDS:
        raise CLanguageError(f"kind phải thuộc {KINDS}, nhận {kind!r}")

    if kind == "query":
        return _parse_query(obj, as_of)

    reason = obj.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise CLanguageError(f"kind={kind} cần 'reason' (lý do bằng lời)")
    if kind == "clarify":
        extra = set(obj) - {"kind", "metric", "candidates", "reason", "ticker", "tickers", "period"}
        if extra:
            raise CLanguageError(f"trường không thuộc ngôn ngữ: {sorted(extra)}")
        metric = _metric(obj.get("metric"))
        candidates = _str_list(obj.get("candidates"), "candidates")
        if len(candidates) < 1:
            raise CLanguageError("clarify cần ít nhất một ứng viên")
        bad = [c for c in candidates if not _candidate_ok(c)]
        if bad:
            raise CLanguageError(f"ứng viên ngoài từ vựng: {bad}; nhận mã chỉ số, nhãn kỳ, {sorted(CLARIFY_TOKENS)}")
        tickers = tuple(t.upper() for t in _str_list(obj.get("tickers"), "tickers") + _str_list(obj.get("ticker"), "ticker"))
        period = _normalize_clarify_period(obj.get("period"))
        return CRequest("clarify", metric=metric, period=period, candidates=candidates, reason=reason.strip(),
                        tickers=tuple(dict.fromkeys(tickers)), source=obj)

    extra = set(obj) - {"kind", "category", "reason", "metric", "ticker", "tickers", "period"}
    if extra:
        raise CLanguageError(f"trường không thuộc ngôn ngữ: {sorted(extra)}")
    category = obj.get("category")
    if category not in UNSUPPORTED_CATEGORIES:
        raise CLanguageError(f"category phải thuộc {sorted(UNSUPPORTED_CATEGORIES)}")
    metric = obj.get("metric") if obj.get("metric") in METRICS else None
    tickers = tuple(t.upper() for t in _str_list(obj.get("tickers"), "tickers") + _str_list(obj.get("ticker"), "ticker"))
    period = _normalize_clarify_period(obj.get("period")) if obj.get("period") is not None else None
    return CRequest("unsupported", metric=metric, period=period, reason=reason.strip(), category=category,
                    tickers=tuple(dict.fromkeys(tickers)), source=obj)


def json_schema() -> dict[str, Any]:
    """JSON Schema của ``c-query-1.0`` (đưa vào prompt C và tài liệu)."""
    period_desc = ("'latest' | 'YYYYQn' (quý đơn lẻ) | 'FYYYYY' (cả năm) | '3M/6M/9MYYYY' (lũy kế) | "
                   "'TTM@YYYY-MM-DD' (4 quý) | 'YYYY-MM-DD' (số dư cuối quý)")
    return {
        "oneOf": [
            {
                "type": "object", "additionalProperties": False, "required": ["kind", "op", "metric"],
                "properties": {
                    "kind": {"const": "query"},
                    "op": {"enum": list(OPS)},
                    "metric": {"enum": sorted(METRICS)},
                    "tickers": {"type": "array", "items": {"type": "string"}},
                    "universe": {"enum": list(UNIVERSES)},
                    "period": {"type": "string", "description": period_desc},
                    "change": {"enum": [*CHANGES, None]},
                    "change_unit": {"enum": [*CHANGE_UNITS, None]},
                    "order": {"enum": ["desc", "asc"]},
                    "top_n": {"type": ["integer", "null"], "minimum": 1},
                    "cmp": {"enum": sorted(SCREEN_OPS)},
                    "threshold": {"type": ["number", "null"]},
                    "assumptions": {"type": "array", "items": {"type": "string"}},
                },
            },
            {
                "type": "object", "additionalProperties": False, "required": ["kind", "metric", "candidates", "reason"],
                "properties": {
                    "kind": {"const": "clarify"},
                    "metric": {"enum": sorted(METRICS)},
                    "tickers": {"type": "array", "items": {"type": "string"}},
                    "candidates": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                    "reason": {"type": "string"},
                },
            },
            {
                "type": "object", "additionalProperties": False, "required": ["kind", "category", "reason"],
                "properties": {
                    "kind": {"const": "unsupported"},
                    "category": {"enum": sorted(UNSUPPORTED_CATEGORIES)},
                    "metric": {"type": "string"},
                    "reason": {"type": "string"},
                },
            },
        ]
    }
