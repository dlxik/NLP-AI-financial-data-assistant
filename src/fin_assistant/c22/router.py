"""Thử nghiệm định tuyến: câu đơn giản cho B0, câu còn lại cho C2.2. Chưa nối vào phiên mù.

B0 bỏ qua phần câu hỏi nó không hiểu, nên có thể trả một số đúng của câu hỏi khác. Bộ định tuyến vì vậy không tìm dấu
hiệu "câu khó" mà làm ngược lại: gỡ khỏi câu mọi cụm từ mà truy vấn B0 giải thích được, và chỉ chọn B0 khi không còn
sót chữ nào. Cách diễn đạt lạ sẽ sang C2.2.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..b0.lexicon import METRIC_PATTERNS, ROE_RE
from ..b0.normalize import normalize
from ..b0.system import B0Answer, B0System
from ..semantic.catalog import METRICS, parse_transform
from ..semantic.result import Status

ROUTER_VERSION = "b0-c22-router-0.1"

_YEAR = re.compile(r"(?<!\d)(20\d{2})(?!\d)")
_QUARTER = re.compile(r"\b(?:quy|q) ?(?:iv|i{1,3}|[1-4])\b")
_SOURCE_NOTE = r"dung dung phien ban bctc hop nhat/vas duoc cap; tien tra vnd, ty le tra ratio"
_PERIOD = (
    r"(?:tai |tinh den |den )?(?:ngay )?(?:31/0?3|30/0?6|30/0?9|31/12)/20\d{2}",
    r"(?:rieng )?(?:quy|q) ?(?:iv|i{1,3}|[1-4]) ?(?:/|-|nam )? ?20\d{2}",
    r"(?:luy ke )?[369] thang(?: dau)?(?: nam)? ?20\d{2}",
    r"(?:ca |trong |cuoi )?nam 20\d{2}",
    r"(?:cuoi )?20\d{2}",
)
_GLUE = r"la|bang|cua|tinh|cho|toi|biet|hay|bao nhieu"
# Câu chú thích công thức đúng với định nghĩa danh mục của chỉ số.
_DEFINITIONS: dict[str, tuple[str, ...]] = {
    "roe_ttm": ("dung lnst me ca nam va binh quan von me dau/cuoi nam",),
    "net_margin": ("dung lnst toan bo chia doanh thu thuan",),
    "liabilities_to_equity": ("khong dung no vay hoac von me",),
}
# Cách nói phạm vi đúng với chỉ số. Phạm vi khác sẽ còn sót lại và đưa câu sang C2.2.
_SCOPES: dict[str, tuple[str, ...]] = {
    "npat": ("hop nhat", "toan bo", "toan tap doan"),
    "npat_parent": ("thuoc co dong me", "co dong me", "cong ty me"),
    "equity_parent": ("thuoc co dong me", "co dong me", "cong ty me"),
    "roe_ttm": ("co dong me", "cong ty me"),
}
_UNIT_NOTES = {
    "VND": ("bao nhieu vnd", "bao nhieu dong", "tra vnd"),
    "ratio": ("theo ty le", "tra ty le", "bao nhieu phan tram", "bao nhieu %"),
    "times": ("bao nhieu lan", "may lan"),
}


@dataclass(frozen=True)
class RouteDecision:
    target: str  # "B0" | "C2.2"
    reason: str
    b0_answer: B0Answer


def _strip(text: str, patterns: tuple[str, ...]) -> str:
    for pattern in patterns:
        text = re.sub(rf"(?<![a-z0-9])(?:{pattern})(?![a-z0-9])", " ", text)
        text = re.sub(r"\s+", " ", text)
    return text


def unexplained_words(question: str, answer: B0Answer) -> list[str]:
    """Các từ trong câu hỏi mà truy vấn của B0 không giải thích được."""
    query = answer.query
    assert query is not None
    transform = parse_transform(query.transform)
    unit = "ratio" if transform.change and METRICS[query.metric].unit == "VND" else METRICS[query.metric].unit
    text = _strip(normalize(question), (_SOURCE_NOTE, *(re.escape(t.lower()) for t in query.tickers)))
    if transform.change == "yoy":
        text = _strip(text, (r"so voi (?:cuoi )?(?:nam )?20\d{2}", r"so voi cung ky(?: nam truoc)?", r"(?:toc do )?tang truong"))
    text = _strip(text, (*_DEFINITIONS.get(query.metric, ()), *_PERIOD))
    if query.metric in ("roe_ttm", "roe_total"):
        text = ROE_RE.sub(" ", text)
    for item in METRIC_PATTERNS:
        if item.target == query.metric:
            text = item.pattern.sub(" ", text)
    # Gỡ phạm vi sau tên chỉ số, vì tên chỉ số có thể chứa phạm vi ("LNST thuộc cổ đông mẹ").
    text = _strip(text, (*_SCOPES.get(query.metric, ()), *_UNIT_NOTES.get(unit, ()), _GLUE))
    return re.findall(r"[a-z0-9%]+", text)


def route(b0: B0System, question: str, question_date: str | None = None) -> RouteDecision:
    answer = b0.answer(question, question_date)

    def c22(reason: str) -> RouteDecision:
        return RouteDecision("C2.2", reason, answer)

    query = answer.query
    if query is None or answer.status in (Status.NOT_APPLICABLE, Status.NEEDS_CLARIFICATION):
        return c22(f"B0 không trả lời được ({answer.status.value})")
    if query.op != "lookup" or len(query.tickers) != 1:
        return c22("không phải tra cứu một mã")
    text = normalize(question)
    years = {int(y) for y in _YEAR.findall(text)}
    change = parse_transform(query.transform).change
    if not years or len(set(_QUARTER.findall(text))) > 1:
        return c22("không nêu đúng một kỳ")
    if len(years) > 1 and not (change == "yoy" and len(years) == 2 and max(years) - min(years) == 1):
        return c22("nhiều năm")
    # B0 mặc định "vốn chủ" là vốn cổ đông mẹ; chỉ nhận khi câu nói rõ phạm vi.
    if query.metric == "equity_parent" and not re.search(r"\bme\b", text):
        return c22("chưa rõ phạm vi vốn chủ")
    if left := unexplained_words(question, answer):
        return c22("còn phần B0 không hiểu: " + " ".join(left))
    return RouteDecision("B0", "B0 hiểu trọn câu", answer)
