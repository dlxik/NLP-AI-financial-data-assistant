"""Lược đồ, kiểm tra cú pháp và phân tích DAG kế hoạch truy vấn con ``c-query-2.2``."""

from __future__ import annotations

from datetime import date
import re
from collections import deque
from dataclasses import dataclass, field
from typing import Any

from ..method_c.language import (
    UNSUPPORTED_CATEGORIES,
    CLanguageError,
    CRequest,
    parse_request,
)
from ..semantic.api import UNIVERSES
from ..semantic.catalog import METRICS
from ..semantic.periods import Period
from ..semantic.query import OPS
from ..semantic.rules import SCREEN_OPS

C22_LANGUAGE_VERSION = "c-query-2.2"
C22_EXECUTOR_VERSION = "c-exec-2.2-proto.2"

C22_EXTRA_METRICS: dict[str, dict[str, str]] = {
    "equity_total": {
        "item_code": "BS.EQUITY_TOTAL",
        "kind": "stock",
        "unit": "VND",
        "name_vi": "Vốn chủ sở hữu (hợp nhất)",
        "groups": "cả hai",
    },
    "nci": {
        "item_code": "BS.NCI",
        "kind": "stock",
        "unit": "VND",
        "name_vi": "Lợi ích cổ đông không kiểm soát",
        "groups": "cả hai",
    },
}
C22_ALLOWED_METRICS: tuple[str, ...] = tuple(sorted(set(METRICS) | set(C22_EXTRA_METRICS)))

LOOKUP_OPS: frozenset[str] = frozenset({"lookup", "rank", "screen"})
CALC_OPS: frozenset[str] = frozenset({"add", "subtract", "multiply", "divide", "avg", "pct_change", "diff_pp"})
ALL_OPS: frozenset[str] = LOOKUP_OPS | CALC_OPS

PLAN_KINDS: tuple[str, ...] = ("plan", "clarify", "unsupported")
INTENTS: tuple[str, ...] = (
    "lookup",
    "compare_change",
    "rank",
    "screen",
    "derived_metric",
    "clarify",
    "unsupported",
)
OWNERSHIP_SCOPES: tuple[str, ...] = ("parent", "total", "not_applicable", "ambiguous")
UNITS: tuple[str, ...] = ("VND", "ratio", "pp", "times")

_STEP_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,15}$")
_PERIOD_RE = re.compile(
    r"^(?:latest|FY\d{4}|(?:3|6|9|12)M\d{4}|\d{4}Q[1-4]|TTM@\d{4}-\d{2}-\d{2}|\d{4}-\d{2}-\d{2})$",
    re.IGNORECASE,
)


def calc_unit(op: str, left: str | None, right: str | None, declared: str | None = None) -> str | None:
    """Đơn vị thật của một phép ghép, dùng chung cho bộ thực thi và verifier. ``None`` = không ghép được.

    ``declared`` chỉ có tác dụng ở phép chia hai số cùng đơn vị: khai ``times`` thì thương là số lần.
    """
    if left is None or right is None:
        return None
    if op in ("add", "avg"):
        return left if left == right else None
    if op == "subtract":
        if left != right:
            return None
        return "pp" if left == "ratio" else left
    if op == "diff_pp":
        return "pp" if left == right == "ratio" else None
    if op == "pct_change":
        return "ratio" if left == right else None
    if op == "multiply":
        for factor in ("ratio", "times"):
            if left == factor:
                return right
            if right == factor:
                return left
        return None
    if op == "divide":
        if left == right:
            return "times" if declared == "times" else "ratio"
        return left if right in ("ratio", "times") else None
    return None


def _clean_str(val: Any) -> str | None:
    if isinstance(val, str) and val.strip():
        return val.strip()
    return None


def _clean_tickers(raw_list: Any, raw_single: Any = None) -> tuple[str, ...]:
    items: list[str] = []
    for src in (raw_list, [raw_single] if isinstance(raw_single, str) else []):
        if isinstance(src, str):
            items.append(src.strip().upper())
        elif isinstance(src, (list, tuple)):
            for x in src:
                if not isinstance(x, str) or not x.strip():
                    raise CLanguageError("danh sách tickers phải gồm các chuỗi khác rỗng")
                items.append(x.strip().upper())
        elif src is not None:
            raise CLanguageError("tickers phải là danh sách chuỗi")
    return tuple(dict.fromkeys(x for x in items if x))


def _clean_str_tuple(raw: Any, field_name: str) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, (list, tuple)) or not all(isinstance(x, str) and x.strip() for x in raw):
        raise CLanguageError(f"'{field_name}' phải là danh sách chuỗi")
    return tuple(x.strip() for x in raw)


@dataclass(frozen=True)
class DecompositionResult:
    """Kết quả phân rã câu hỏi tiếng Việt trước khi lập kế hoạch truy vấn con."""

    intent: str = "lookup"
    tickers: tuple[str, ...] = ()
    periods: tuple[str, ...] = ()
    ownership_scope: str = "not_applicable"
    expected_unit: str | None = None
    sub_questions: tuple[str, ...] = ()
    ambiguity_reason: str | None = None
    clarify_candidates: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent,
            "tickers": list(self.tickers),
            "periods": list(self.periods),
            "ownership_scope": self.ownership_scope,
            "expected_unit": self.expected_unit,
            "sub_questions": list(self.sub_questions),
            "ambiguity_reason": self.ambiguity_reason,
            "clarify_candidates": list(self.clarify_candidates),
        }


@dataclass(frozen=True)
class PlanStep:
    """Một bước trong kế hoạch truy vấn con (tra cứu Semantic Layer hoặc phép ghép DAG)."""

    step_id: str
    op: str
    metric: str | None = None
    ticker: str | None = None
    tickers: tuple[str, ...] = ()
    universe: str | None = None
    period: str | None = None
    unit: str | None = None
    depends_on: tuple[str, ...] = ()
    operands: tuple[str, ...] = ()
    change: str | None = None
    change_unit: str | None = None
    cmp: str | None = None
    threshold: float | None = None
    order: str | None = None
    top_n: int | None = None
    request: CRequest | None = field(default=None, compare=False)
    source: dict[str, Any] = field(default_factory=dict, compare=False)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"step_id": self.step_id, "op": self.op}
        for key in ("metric", "ticker", "universe", "period", "unit", "change", "change_unit", "cmp", "order"):
            val = getattr(self, key)
            if val is not None:
                out[key] = val
        if self.tickers:
            out["tickers"] = list(self.tickers)
        if self.depends_on:
            out["depends_on"] = list(self.depends_on)
        if self.operands:
            out["operands"] = list(self.operands)
        if self.threshold is not None:
            out["threshold"] = self.threshold
        if self.top_n is not None:
            out["top_n"] = self.top_n
        return out


@dataclass(frozen=True)
class SubQueryPlan:
    """Kế hoạch có cấu trúc ``c-query-2.2`` (plan | clarify | unsupported)."""

    kind: str
    steps: tuple[PlanStep, ...] = ()
    output_step: str | None = None
    output_ticker: str | None = None
    output_period: str | None = None
    output_metric: str | None = None
    output_unit: str | None = None
    metric: str | None = None
    tickers: tuple[str, ...] = ()
    period: str | None = None
    candidates: tuple[str, ...] = ()
    category: str | None = None
    reason: str | None = None
    assumptions: tuple[str, ...] = ()
    split_operands: tuple[str, ...] = ()  # toán hạng viết gộp đã được tách thành bước tra riêng
    source: dict[str, Any] = field(default_factory=dict, compare=False)

    def step_map(self) -> dict[str, PlanStep]:
        return {step.step_id: step for step in self.steps}

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"kind": self.kind}
        if self.kind == "plan":
            out["steps"] = [s.to_dict() for s in self.steps]
            out["output_step"] = self.output_step
            for key in ("output_ticker", "output_period", "output_metric", "output_unit"):
                val = getattr(self, key)
                if val is not None:
                    out[key] = val
            if self.assumptions:
                out["assumptions"] = list(self.assumptions)
            if self.split_operands:
                out["split_operands"] = list(self.split_operands)
            return out
        if self.metric is not None:
            out["metric"] = self.metric
        if self.tickers:
            out["tickers"] = list(self.tickers)
        if self.period is not None:
            out["period"] = self.period
        if self.candidates:
            out["candidates"] = list(self.candidates)
        if self.category is not None:
            out["category"] = self.category
        if self.reason is not None:
            out["reason"] = self.reason
        return out


@dataclass(frozen=True)
class C22Response:
    """Bản ghi đầy đủ từ LLM của C2.2: khối phân rã + kế hoạch truy vấn con."""

    decomposition: DecompositionResult
    plan: SubQueryPlan

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": C22_LANGUAGE_VERSION,
            "decomposition": self.decomposition.to_dict(),
            "plan": self.plan.to_dict(),
        }


def topological_order(plan: SubQueryPlan) -> list[PlanStep]:
    """Trả thứ tự topo của DAG bước kế hoạch; ném ``CLanguageError`` nếu có chu trình."""
    steps = plan.steps
    by_id = plan.step_map()
    indegree: dict[str, int] = {s.step_id: 0 for s in steps}
    dependents: dict[str, list[str]] = {s.step_id: [] for s in steps}

    for step in steps:
        deps = tuple(dict.fromkeys([*step.depends_on, *step.operands]))
        for dep in deps:
            if dep == step.step_id:
                raise CLanguageError(f"Bước '{step.step_id}' tự tham chiếu chính nó")
            if dep not in by_id:
                raise CLanguageError(f"Bước '{step.step_id}' tham chiếu bước không tồn tại: {dep!r}")
            indegree[step.step_id] += 1
            dependents[dep].append(step.step_id)

    queue = deque(s.step_id for s in steps if indegree[s.step_id] == 0)
    ordered: list[PlanStep] = []
    while queue:
        sid = queue.popleft()
        ordered.append(by_id[sid])
        for nxt in dependents[sid]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if len(ordered) != len(steps):
        raise CLanguageError("Kế hoạch có vòng lặp phụ thuộc (cycle)")
    return ordered


def _parse_decomposition(raw: Any) -> DecompositionResult:
    if raw is None:
        return DecompositionResult()
    if not isinstance(raw, dict):
        raise CLanguageError("'decomposition' phải là JSON object")
    intent = _clean_str(raw.get("intent")) or "lookup"
    if intent not in INTENTS:
        raise CLanguageError(f"decomposition.intent phải thuộc {INTENTS}, nhận {intent!r}")
    scope = _clean_str(raw.get("ownership_scope")) or "not_applicable"
    if scope not in OWNERSHIP_SCOPES:
        raise CLanguageError(
            f"decomposition.ownership_scope phải thuộc {OWNERSHIP_SCOPES}, nhận {scope!r}"
        )
    exp_unit = _clean_str(raw.get("expected_unit"))
    if exp_unit is not None and exp_unit not in UNITS:
        raise CLanguageError(f"decomposition.expected_unit phải thuộc {UNITS}, nhận {exp_unit!r}")
    return DecompositionResult(
        intent=intent,
        tickers=_clean_tickers(raw.get("tickers")),
        periods=_clean_str_tuple(raw.get("periods"), "decomposition.periods"),
        ownership_scope=scope,
        expected_unit=exp_unit,
        sub_questions=_clean_str_tuple(raw.get("sub_questions"), "decomposition.sub_questions"),
        ambiguity_reason=_clean_str(raw.get("ambiguity_reason")),
        clarify_candidates=_clean_str_tuple(
            raw.get("clarify_candidates"), "decomposition.clarify_candidates"
        ),
    )


_HYBRID_FY_RE = re.compile(r"^FY(\d{4})(?:-12-31|Q4)$", re.IGNORECASE)
_FY_RANGE_RE = re.compile(r"FY([0-9]{4})\s*[-–]\s*FY([0-9]{4})", re.IGNORECASE)


def _canonicalize_period_label(label: str) -> str:
    """Chuẩn hóa bí danh FY và hướng dẫn sửa khi thiếu loại kỳ."""
    if m := _HYBRID_FY_RE.match(label):
        return f"FY{m.group(1)}"
    if re.fullmatch(r"[0-9]{4}", label):
        raise CLanguageError(
            f"Nhãn kỳ {label!r} thiếu loại kỳ. Với cả năm dùng 'FY{label}', "
            f"với quý dùng '{label}Q1'…'{label}Q4' theo câu hỏi. "
            "Sửa nhãn năm chưa đủ loại kỳ trong mọi trường period, output_period và decomposition.periods.",
            "period_outside_language",
        )
    return label


def _validate_period_label(period: str | None, *, output: bool = False) -> str | None:
    label = _clean_str(period)
    if label is None:
        return None
    if output and (years := _FY_RANGE_RE.fullmatch(label)):
        final_year = max(years.groups())
        raise CLanguageError(
            "plan.output_period chứa hai năm, nhưng đầu ra cần một kỳ. "
            f"Năm cuối là FY{final_year}. Kiểm tra công thức và kỳ của các toán hạng trước khi đặt kỳ đầu ra.",
            "period_outside_language",
        )
    label = _canonicalize_period_label(label)
    if not _PERIOD_RE.match(label):
        if m_hyb := re.match(r"^FY(\d{4})(?:-\d{2}-\d{2}|Q[1-4])$", label, re.IGNORECASE):
            y = m_hyb.group(1)
            raise CLanguageError(
                f"nhãn kỳ không thuộc ngôn ngữ: {label!r}. KHÔNG ghép 'FY' với ngày/quý; "
                f"hãy sửa thành 'FY{y}' (cả năm) hoặc '{y}-12-31' (số dư cuối năm) hoặc '{y}Q4' (quý).",
                "period_outside_language",
            )
        raise CLanguageError(
            f"nhãn kỳ không thuộc ngôn ngữ: {label!r}. CHỈ dùng định dạng hợp lệ: "
            "'FY2024' (cả năm), '2024Q4' (quý), '2024-12-31' (ngày cuối quý), '9M2024' (lũy kế), "
            "'TTM@2024-12-31', hoặc 'latest' (KHÔNG viết 'FY2024Q4', 'FY25', 'FY2023-12-31', hay 'FY2023-FY2022').",
            "period_outside_language",
        )
    return label


def _parse_lookup_step(
    raw: dict[str, Any],
    *,
    step_id: str,
    op: str,
    unit: str | None,
    as_of: str | None,
) -> PlanStep:
    if isinstance(raw.get("operands"), (list, tuple)) and raw["operands"]:
        raise CLanguageError(f"Bước tra cứu '{step_id}' ({op}) không được có 'operands'")

    metric_raw = _clean_str(raw.get("metric"))
    if metric_raw in C22_EXTRA_METRICS:
        if op != "lookup":
            raise CLanguageError(
                f"Chỉ số bổ sung '{metric_raw}' ở bước '{step_id}' chỉ hỗ trợ op='lookup'",
                "operation_outside_language",
            )
        if raw.get("change") is not None or raw.get("change_unit") is not None:
            raise CLanguageError(
                "Chỉ số bổ sung chỉ hỗ trợ tra cứu trực tiếp; dùng bước subtract/pct_change để tính biến động",
                "transform_outside_language",
            )
        tickers = _clean_tickers(raw.get("tickers"), raw.get("ticker"))
        if len(tickers) != 1:
            raise CLanguageError(f"Bước '{step_id}' ({metric_raw}) cần đúng 1 mã trong 'tickers'")
        period = _validate_period_label(raw.get("period")) or "latest"
        if re.match(r"^(?:3|6|9|12)M\d{4}$", period, re.IGNORECASE) or period.upper().startswith("TTM@"):
            raise CLanguageError(
                f"{metric_raw!r} là số dư cuối quý, không hỗ trợ kỳ {period!r}",
                "transform_outside_language",
            )
        if re.match(r"^\d{4}-\d{2}-\d{2}$", period):
            try:
                d = date.fromisoformat(period)
            except ValueError:
                raise CLanguageError(f"ngày không hợp lệ: {period!r}") from None
            p = Period(d.year, (d.month - 1) // 3 + 1)
            if p.end_date() != d:
                raise CLanguageError(f"{period}: chỉ nhận ngày cuối quý", "period_outside_language")
        return PlanStep(
            step_id=step_id,
            op="lookup",
            metric=metric_raw,
            ticker=tickers[0],
            tickers=tickers,
            period=period,
            unit=unit or C22_EXTRA_METRICS[metric_raw]["unit"],
            request=None,
            source=raw,
        )

    q_obj: dict[str, Any] = {"kind": "query", "op": op}
    for key in (
        "metric",
        "tickers",
        "ticker",
        "universe",
        "period",
        "change",
        "change_unit",
        "order",
        "top_n",
        "cmp",
        "threshold",
    ):
        if raw.get(key) is not None:
            q_obj[key] = raw[key]
    canon_period = _clean_str(q_obj.get("period"))
    if canon_period is not None:
        canon_period = _canonicalize_period_label(canon_period)
        q_obj["period"] = canon_period
    req = parse_request(q_obj, as_of=as_of)
    assert req.query is not None
    tickers = req.query.tickers
    inferred_unit = unit or METRICS[req.query.metric].unit
    return PlanStep(
        step_id=step_id,
        op=op,
        metric=req.query.metric,
        ticker=tickers[0] if len(tickers) == 1 else None,
        tickers=tickers,
        universe=req.query.universe,
        period=canon_period or req.query.period,
        unit=inferred_unit,
        change=_clean_str(raw.get("change")),
        change_unit=_clean_str(raw.get("change_unit")),
        cmp=_clean_str(raw.get("cmp")),
        threshold=float(raw["threshold"]) if raw.get("threshold") is not None else None,
        order=_clean_str(raw.get("order")),
        top_n=int(raw["top_n"]) if raw.get("top_n") is not None else None,
        request=req,
        source=raw,
    )


def _parse_calc_step(
    raw: dict[str, Any],
    *,
    step_id: str,
    op: str,
    unit: str | None,
    all_ids: set[str],
) -> PlanStep:
    if raw.get("metric") is not None or raw.get("tickers") is not None or raw.get("ticker") is not None:
        # Cho phép nếu None/rỗng; chỉ kiểm tra operands không nhận số thô.
        pass
    raw_operands = raw.get("operands")
    raw_depends = _clean_str_tuple(raw.get("depends_on"), f"{step_id}.depends_on")
    if raw_operands is None and len(raw_depends) == 2:
        operands = raw_depends
    else:
        operands = _clean_str_tuple(raw_operands, f"{step_id}.operands")

    if len(operands) != 2:
        raise CLanguageError(
            f"Bước phép tính '{step_id}' ({op}) cần đúng 2 'operands' là step_id"
        )
    for ref in (*operands, *raw_depends):
        if ref == step_id:
            raise CLanguageError(f"Bước '{step_id}' không thể tự tham chiếu chính nó")
        if ref not in all_ids:
            raise CLanguageError(
                f"Bước '{step_id}' tham chiếu operand={ref!r} không phải step_id đã định nghĩa "
                f"(chỉ chấp nhận các step_id trong {sorted(all_ids)}). "
                "Hãy tạo các bước op='lookup' riêng cho từng chỉ tiêu/kỳ trước rồi mới truyền [step_id_1, step_id_2] vào 'operands'."
            )
    depends = tuple(dict.fromkeys([*operands, *raw_depends]))
    return PlanStep(
        step_id=step_id,
        op=op,
        unit=unit,
        depends_on=depends,
        operands=operands,
        source=raw,
    )


_INLINE_NOISE = frozenset({"lookup", "op", "metric", "period", "ticker", "tickers"})
_TICKER_TOKEN_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,11}$")


def _parse_inline_operand(text: str) -> tuple[str, str, str | None] | None:
    """Đọc toán hạng viết gộp, ví dụ ``lookup [total_assets, FY2023]`` hoặc ``lookup npat VNM FY2024``.

    Trả ``(chỉ tiêu, kỳ, mã hoặc None)``. Trả ``None`` nếu thiếu chỉ tiêu, thiếu kỳ hoặc còn phần không hiểu.
    """
    # "total_assets@FY2023" tách được ở "@", còn "TTM@2024-12-31" là một nhãn kỳ.
    spaced = re.sub(r"(?<!TTM)@", " ", text, flags=re.IGNORECASE)
    metrics: list[str] = []
    periods: list[str] = []
    tickers: list[str] = []
    for token in re.split(r"[\s,;:=|()\[\]{}'\"]+", spaced):
        if not token or token.lower() in _INLINE_NOISE:
            continue
        label = _canonicalize_period_label(token)
        if token in C22_ALLOWED_METRICS:
            metrics.append(token)
        elif _PERIOD_RE.match(label) and label.lower() != "latest":
            periods.append(label)
        elif _TICKER_TOKEN_RE.match(token):
            tickers.append(token)
        else:
            return None
    if len(metrics) != 1 or len(periods) != 1 or len(tickers) > 1:
        return None
    return metrics[0], periods[0], tickers[0] if tickers else None


def _split_inline_operands(raw_steps: list[Any], plan_ticker: str | None) -> tuple[list[Any], tuple[str, ...]]:
    """Tách toán hạng viết gộp thành bước ``lookup`` riêng, dùng lại bước đã có nếu trùng.

    Chỉ tách khi biết đủ chỉ tiêu, kỳ và mã. Trường hợp khác giữ nguyên để bộ đọc báo lỗi như cũ.
    """
    if not all(isinstance(s, dict) for s in raw_steps):
        return raw_steps, ()
    ids = {s.get("step_id") for s in raw_steps if isinstance(s.get("step_id"), str)}
    lookups: dict[tuple[str, str, str], str] = {}
    plan_tickers: set[str] = {plan_ticker.upper()} if plan_ticker else set()
    for s in raw_steps:
        if s.get("op") not in LOOKUP_OPS:
            continue
        found = _clean_tickers(s.get("tickers"), s.get("ticker"))
        plan_tickers.update(found)
        plain = s["op"] == "lookup" and s.get("change") is None and len(found) == 1
        if plain and isinstance(s.get("metric"), str) and isinstance(s.get("period"), str) and s.get("step_id") in ids:
            key = (s["metric"].strip(), _canonicalize_period_label(s["period"].strip()).upper(), found[0])
            lookups.setdefault(key, s["step_id"])

    out: list[Any] = []
    split: list[str] = []
    for s in raw_steps:
        operands = s.get("operands")
        if s.get("op") not in CALC_OPS or not isinstance(operands, (list, tuple)):
            out.append(s)
            continue
        renamed: dict[str, str] = {}
        for text in operands:
            if not isinstance(text, str) or text.strip() in ids or text in renamed:
                continue
            parsed = _parse_inline_operand(text)
            if parsed is None:
                continue
            metric, period, ticker = parsed
            if ticker is None and len(plan_tickers) == 1:
                ticker = next(iter(plan_tickers))
            if ticker is None:
                continue
            key = (metric, period.upper(), ticker)
            if key not in lookups:
                num = 1
                while f"Q{num}" in ids:
                    num += 1
                lookups[key] = f"Q{num}"
                ids.add(f"Q{num}")
                out.append({"step_id": f"Q{num}", "op": "lookup", "metric": metric, "tickers": [ticker], "period": period})
            renamed[text] = lookups[key]
            split.append(text)
        if renamed:
            s = {**s, "operands": [renamed.get(x, x) if isinstance(x, str) else x for x in operands]}
            # depends_on do bộ đọc suy lại từ operands; bản gốc có thể còn chứa chuỗi viết gộp.
            s.pop("depends_on", None)
        out.append(s)
    return out, tuple(split)


def _drop_unused_output_placeholder(raw_steps: list[Any], output_step: str | None) -> list[Any]:
    """Drop a stray step named output_step only when the plan already identifies its real output."""
    if not output_step or not all(isinstance(step, dict) for step in raw_steps):
        return raw_steps
    placeholders = [
        step for step in raw_steps if (_clean_str(step.get("step_id")) or "").lower() == "output_step"
    ]
    if len(placeholders) != 1:
        return raw_steps
    placeholder = placeholders[0]
    kept = [step for step in raw_steps if step is not placeholder]
    if not any(_clean_str(step.get("step_id")) == output_step for step in kept):
        return raw_steps
    for step in kept:
        for field in ("operands", "depends_on"):
            refs = step.get(field)
            if isinstance(refs, (tuple, list)) and any(
                (_clean_str(ref) or "").lower() == "output_step" for ref in refs
            ):
                return raw_steps
    return kept


def _parse_plan(raw: Any, *, as_of: str | None) -> SubQueryPlan:
    if not isinstance(raw, dict):
        raise CLanguageError("'plan' phải là JSON object")
    kind = _clean_str(raw.get("kind"))
    if kind not in PLAN_KINDS:
        raise CLanguageError(f"plan.kind phải thuộc {PLAN_KINDS}, nhận {kind!r}")

    if kind == "clarify":
        reason = _clean_str(raw.get("reason"))
        if not reason:
            raise CLanguageError("plan.kind='clarify' cần 'reason'")
        metric = _clean_str(raw.get("metric"))
        tickers = _clean_tickers(raw.get("tickers"), raw.get("ticker"))
        candidates = _clean_str_tuple(raw.get("candidates"), "plan.candidates")
        if metric is None and len(candidates) == 2 and set(candidates) == {"roe_ttm", "roe_total"}:
            metric = "roe_ttm"
        period = _validate_period_label(raw.get("period"))
        c1_clarify = {
            "kind": "clarify",
            "metric": metric,
            "candidates": list(candidates),
            "reason": reason,
            "tickers": list(tickers),
        }
        req = parse_request(c1_clarify, as_of=as_of)
        return SubQueryPlan(
            kind="clarify",
            metric=req.metric,
            tickers=req.tickers,
            period=period,
            candidates=req.candidates,
            reason=req.reason,
            source=raw,
        )

    if kind == "unsupported":
        reason = _clean_str(raw.get("reason"))
        category = _clean_str(raw.get("category"))
        if not reason:
            raise CLanguageError("plan.kind='unsupported' cần 'reason'")
        if category not in UNSUPPORTED_CATEGORIES:
            raise CLanguageError(
                f"plan.category phải thuộc {sorted(UNSUPPORTED_CATEGORIES)}, nhận {category!r}"
            )
        metric_raw = _clean_str(raw.get("metric"))
        metric = metric_raw if metric_raw in C22_ALLOWED_METRICS else None
        tickers = _clean_tickers(raw.get("tickers"), raw.get("ticker"))
        period = _validate_period_label(raw.get("period"))
        return SubQueryPlan(
            kind="unsupported",
            metric=metric,
            tickers=tickers,
            period=period,
            category=category,
            reason=reason,
            source=raw,
        )

    raw_steps = raw.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise CLanguageError("plan.kind='plan' cần danh sách 'steps' khác rỗng")
    output_step = _clean_str(raw.get("output_step"))
    raw_steps = _drop_unused_output_placeholder(raw_steps, output_step)
    raw_steps, split_operands = _split_inline_operands(raw_steps, _clean_str(raw.get("output_ticker")))

    seen_ids: set[str] = set()
    raw_ids: list[str] = []
    for idx, item in enumerate(raw_steps):
        if not isinstance(item, dict):
            raise CLanguageError(f"steps[{idx}] phải là JSON object")
        sid = _clean_str(item.get("step_id"))
        if not sid or not _STEP_ID_RE.match(sid):
            raise CLanguageError(f"steps[{idx}].step_id không hợp lệ: {item.get('step_id')!r}")
        if sid.lower() in {"output_step", "output", "result_step"}:
            raise CLanguageError(
                f"steps[{idx}].step_id không được đặt là {sid!r}; hãy dùng 'Q1', 'Q2', 'Q3', ... và bỏ bước dư thừa."
            )
        if sid in seen_ids:
            raise CLanguageError(f"step_id bị trùng: {sid!r}")
        seen_ids.add(sid)
        raw_ids.append(sid)

    steps: list[PlanStep] = []
    for sid, item in zip(raw_ids, raw_steps):
        op = _clean_str(item.get("op"))
        if op not in ALL_OPS:
            raise CLanguageError(
                f"Bước '{sid}' có op={op!r} không thuộc {sorted(ALL_OPS)}",
                "operation_outside_language",
            )
        unit = _clean_str(item.get("unit"))
        if unit is not None and unit not in UNITS:
            raise CLanguageError(f"Bước '{sid}' có unit={unit!r} không thuộc {UNITS}")
        if op in LOOKUP_OPS:
            steps.append(_parse_lookup_step(item, step_id=sid, op=op, unit=unit, as_of=as_of))
        else:
            steps.append(_parse_calc_step(item, step_id=sid, op=op, unit=unit, all_ids=seen_ids))

    if not output_step or output_step not in seen_ids:
        raise CLanguageError(
            f"plan.output_step={output_step!r} phải khớp một step_id trong {raw_ids}"
        )
    output_unit = _clean_str(raw.get("output_unit"))
    if output_unit is not None and output_unit not in UNITS:
        raise CLanguageError(f"plan.output_unit phải thuộc {UNITS}, nhận {output_unit!r}")

    output_ticker = _clean_str(raw.get("output_ticker"))
    if output_ticker is not None:
        output_ticker = output_ticker.upper()
    output_period = _validate_period_label(raw.get("output_period"), output=True)
    output_metric = _clean_str(raw.get("output_metric"))
    assumptions = _clean_str_tuple(raw.get("assumptions"), "plan.assumptions")

    plan = SubQueryPlan(
        kind="plan",
        steps=tuple(steps),
        output_step=output_step,
        output_ticker=output_ticker,
        output_period=output_period,
        output_metric=output_metric,
        output_unit=output_unit,
        assumptions=assumptions,
        split_operands=split_operands,
        source=raw,
    )
    topological_order(plan)
    return plan


def parse_c22_response(obj: Any, *, as_of: str | None = None) -> C22Response:
    """Phân tích JSON từ LLM hoặc file offline thành :class:`C22Response`."""
    if not isinstance(obj, dict):
        raise CLanguageError("Đầu ra phải là một JSON object")
    if "plan" in obj:
        decomposition = _parse_decomposition(obj.get("decomposition"))
        plan = _parse_plan(obj.get("plan"), as_of=as_of)
        return C22Response(decomposition=decomposition, plan=plan)
    if "kind" in obj:
        decomposition = _parse_decomposition(obj.get("decomposition"))
        plan = _parse_plan(obj, as_of=as_of)
        return C22Response(decomposition=decomposition, plan=plan)
    raise CLanguageError("Thiếu trường 'plan' trong JSON c-query-2.2")


def c22_response_json_schema() -> dict[str, Any]:
    """JSON Schema gọn thân thiện với Ollama GBNF cho ``c-query-2.2``."""
    str_arr = {"type": "array", "items": {"type": "string"}}
    nullable_str = {"type": ["string", "null"]}
    step_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["step_id", "op"],
        "properties": {
            "step_id": {"type": "string"},
            "op": {"enum": sorted(ALL_OPS)},
            "metric": {"enum": [*C22_ALLOWED_METRICS, None]},
            "ticker": nullable_str,
            "tickers": {"type": ["array", "null"], "items": {"type": "string"}},
            "universe": {"enum": [*UNIVERSES, None]},
            "period": nullable_str,
            "unit": {"enum": [*UNITS, None]},
            "depends_on": {"type": ["array", "null"], "items": {"type": "string"}},
            "operands": {"type": ["array", "null"], "items": {"type": "string"}},
            "change": {"enum": ["yoy", "qoq", None]},
            "change_unit": {"enum": ["pct", "pp", "vnd", None]},
            "order": {"enum": ["desc", "asc", None]},
            "top_n": {"type": ["integer", "null"]},
            "cmp": {"enum": [*sorted(SCREEN_OPS), None]},
            "threshold": {"type": ["number", "null"]},
        },
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["decomposition", "plan"],
        "properties": {
            "decomposition": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "intent",
                    "tickers",
                    "periods",
                    "ownership_scope",
                    "expected_unit",
                    "sub_questions",
                ],
                "properties": {
                    "intent": {"enum": list(INTENTS)},
                    "tickers": str_arr,
                    "periods": str_arr,
                    "ownership_scope": {"enum": list(OWNERSHIP_SCOPES)},
                    "expected_unit": {"enum": [*UNITS, None]},
                    "sub_questions": str_arr,
                    "ambiguity_reason": nullable_str,
                    "clarify_candidates": {"type": ["array", "null"], "items": {"type": "string"}},
                },
            },
            "plan": {
                "type": "object",
                "additionalProperties": False,
                "required": ["kind"],
                "properties": {
                    "kind": {"enum": list(PLAN_KINDS)},
                    "steps": {"type": ["array", "null"], "items": step_schema},
                    "output_step": nullable_str,
                    "output_ticker": nullable_str,
                    "output_period": nullable_str,
                    "output_metric": nullable_str,
                    "output_unit": {"enum": [*UNITS, None]},
                    "metric": {"enum": [*C22_ALLOWED_METRICS, None]},
                    "tickers": {"type": ["array", "null"], "items": {"type": "string"}},
                    "period": nullable_str,
                    "candidates": {"type": ["array", "null"], "items": {"type": "string"}},
                    "category": {"enum": [*sorted(UNSUPPORTED_CATEGORIES), None]},
                    "reason": nullable_str,
                    "assumptions": {"type": ["array", "null"], "items": {"type": "string"}},
                },
            },
        },
    }
