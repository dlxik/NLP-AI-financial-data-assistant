"""Bộ chạy truy vấn chẩn đoán (Đề cương mục 6.5): tách lỗi hiểu câu khỏi lỗi thực thi / dữ liệu.

Người gán nhãn (TV4) viết cho mỗi ca lỗi một **truy vấn chuẩn**; bộ chạy bỏ qua lớp hiểu câu (không
LLM, không bộ quy tắc), đưa thẳng truy vấn chuẩn vào **cùng bộ thực thi** của C/B0 và cùng Snapshot:

- truy vấn chuẩn cho kết quả đúng nhưng hệ thống sai → lỗi nằm ở lớp **hiểu câu**;
- truy vấn chuẩn vẫn sai → lỗi ở **công thức / bộ thực thi / dữ liệu**. Để tách tiếp dữ liệu khỏi công
  thức, bộ chạy tính thêm cây số học ``gold_query`` của TV4 (phép + − × ÷ trên ô số) **trên cùng
  Snapshot**: cây khớp Gold mà bộ thực thi lệch → công thức / quy tắc; cây cũng lệch → dữ liệu.

Bộ chạy **không đọc Gold, không chấm**: nó chỉ xuất dự đoán theo Output Contract (``question_id`` = mã
ca ``DX…``) và giá trị cây trên dữ liệu; TV5 chấm bằng Bộ chấm v1.1 như mọi lượt chạy khác.

Hai trường đầu vào của một ca trong sổ ``runs/phase3/diagnostics/register.json``:

``canonical_query``
    Truy vấn chuẩn. Nhận (a) JSON ``c-query-1.0`` đầy đủ (có ``kind``), hoặc (b) **dạng của người gán
    nhãn** dùng từ vựng Gold / Output Contract: ``{"metric": "net_revenue_yoy", "ticker": "FPT",
    "period": "FY2024"}``; ``metric`` có thể mang hậu tố ``_yoy``, ``_qoq``, ``_yoy_pp``, ``_qoq_pp``,
    ``_delta`` (khi đó cần ``"change"``); hành động: ``{"action": "clarify", "metric": ..., "candidates":
    [...]}`` / ``{"action": "unsupported", "category": ..., "reason": ...}``.
``gold_query``
    Cây số học TV4 (``benchmark/phase3/diagnostics.mjs``): ``input``/``cell_id``, ``constant``/``value``,
    ``add``/``subtract``/``multiply``/``divide`` với hai ``args``. Tính bằng duyệt cây — không ``eval``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Protocol

from ..devset import DevDataError, parse_source_key
from ..pipelines.contract import validate_output_contract
from ..semantic.catalog import ITEMS, METRICS
from ..semantic.periods import Period
from ..semantic.store import FactStore
from .executor import run_request
from .language import KINDS, CLanguageError, parse_request
from .pipeline import outcome_of

DIAG_PIPELINE = "C-diag"
DIAG_RUNNER_VERSION = "diag-1.0"
TREE_OPS = ("add", "subtract", "multiply", "divide")
MAX_TREE_DEPTH = 32
_SUFFIXES = (("_yoy_pp", "yoy", "pp"), ("_qoq_pp", "qoq", "pp"), ("_yoy", "yoy", "pct"),
             ("_qoq", "qoq", "pct"), ("_delta", None, "vnd"))


class AnnotationError(ValueError):
    """Truy vấn chuẩn / cây số học viết sai định dạng (người gán nhãn cần sửa)."""


# ---------------------------------------------------------------------------
# Truy vấn chuẩn của người gán nhãn → JSON c-query-1.0
# ---------------------------------------------------------------------------
def split_contract_metric(name: str) -> tuple[str, str | None, str | None]:
    """``"net_revenue_yoy"`` → ``("net_revenue", "yoy", "pct")``; ``"gross_margin_yoy_pp"`` → (…, "yoy", "pp")."""
    if name in METRICS:
        return name, None, None
    for suffix, change, unit in _SUFFIXES:
        if name.endswith(suffix) and name[: -len(suffix)] in METRICS:
            return name[: -len(suffix)], change, unit
    return name, None, None  # để bộ chuyển báo "chỉ số ngoài danh mục"


def annotator_to_c(obj: dict[str, Any]) -> dict[str, Any]:
    """Dạng của người gán nhãn → JSON ``c-query-1.0`` (chưa kiểm tra; :func:`parse_request` kiểm tra)."""
    if not isinstance(obj, dict):
        raise AnnotationError("canonical_query phải là JSON object")
    if "kind" in obj:
        return dict(obj)
    data = dict(obj)
    action = data.pop("action", None)
    if action in ("clarify", "unsupported"):
        return {"kind": action, **data}
    if action not in (None, "query", "answer"):
        raise AnnotationError(f"action không hợp lệ: {action!r} (query | clarify | unsupported)")
    metric, change, unit = split_contract_metric(str(data.get("metric", "")))
    data["metric"] = metric
    if change is not None:
        if data.get("change") not in (None, change):
            raise AnnotationError(f"metric {obj['metric']!r} mâu thuẫn với change={data['change']!r}")
        data["change"] = change
    if unit is not None:
        if data.get("change_unit") not in (None, unit):
            raise AnnotationError(f"metric {obj['metric']!r} mâu thuẫn với change_unit={data['change_unit']!r}")
        data["change_unit"] = unit
        if unit == "vnd" and data.get("change") is None:
            raise AnnotationError("hậu tố _delta cần nêu 'change' (yoy | qoq)")
    return {"kind": "query", **data}


# ---------------------------------------------------------------------------
# Cây số học của TV4
# ---------------------------------------------------------------------------
class CellResolver(Protocol):
    def __call__(self, cell_id: str) -> tuple[float, str]: ...


def store_cell_resolver(store: FactStore, as_of: str | None) -> Callable[[str], tuple[float, str]]:
    """Đọc ô ``<TICKER>_<khóa>`` (vd ``FPT_npat_parent24``) từ Snapshot / store — cùng dữ liệu với bộ thực thi."""

    def resolve(cell_id: str) -> tuple[float, str]:
        ticker, _, key = cell_id.partition("_")
        try:
            item_code, year = parse_source_key(key)
        except DevDataError as exc:
            raise AnnotationError(str(exc)) from None
        flow = ITEMS[item_code].item_type == "flow"
        fact = store.lookup(ticker, item_code, Period(year, 4), as_of=as_of, period_type="YTD" if flow else "Q")
        if fact is None:
            raise LookupError(f"{cell_id}: không có ô {item_code} {'FY' if flow else 'cuối năm'} {year} "
                              f"của {ticker} trong dữ liệu (tới ngày {as_of})")
        return fact.value, fact.source_ref

    return resolve


def table_cell_resolver(cells: Iterable[dict[str, Any]]) -> Callable[[str], tuple[float, str]]:
    """Đọc ô từ bảng ``source-table.json`` (chép tay từ PDF của TV4)."""
    table = {f"{c['ticker']}_{c['key']}": c for c in cells}

    def resolve(cell_id: str) -> tuple[float, str]:
        if cell_id not in table:
            raise LookupError(f"{cell_id}: không có trong bảng ô nguồn")
        c = table[cell_id]
        return float(c["value_vnd"]), str((c.get("source_ref") or {}).get("document_id", ""))

    return resolve


def evaluate_tree(node: Any, resolve: Callable[[str], tuple[float, str]],
                  used: list[dict[str, Any]] | None = None, depth: int = 0) -> float:
    """Tính cây ``gold_query`` (duyệt đệ quy có giới hạn độ sâu; không ``eval``)."""
    if depth > MAX_TREE_DEPTH:
        raise AnnotationError("cây quá sâu")
    if not isinstance(node, dict):
        raise AnnotationError("nút cây phải là object")
    op = node.get("op")
    if op == "input":
        cell_id = node.get("cell_id")
        if not isinstance(cell_id, str) or not cell_id:
            raise AnnotationError("nút input cần cell_id")
        value, ref = resolve(cell_id)
        if used is not None:
            used.append({"cell_id": cell_id, "value": value, "source_ref": ref})
        return value
    if op == "constant":
        value = node.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise AnnotationError("nút constant cần value là số hữu hạn")
        return float(value)
    if op not in TREE_OPS:
        raise AnnotationError(f"phép không hỗ trợ: {op!r}")
    args = node.get("args")
    if not isinstance(args, list) or len(args) != 2:
        raise AnnotationError(f"{op} cần đúng 2 args")
    a, b = (evaluate_tree(x, resolve, used, depth + 1) for x in args)
    if op == "add":
        return a + b
    if op == "subtract":
        return a - b
    if op == "multiply":
        return a * b
    if b == 0:
        raise ZeroDivisionError("chia cho 0 trong cây số học")
    return a / b


# ---------------------------------------------------------------------------
# Chạy một ca
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class DiagnosticRun:
    record: dict[str, Any]
    """Báo cáo của ca (chuyển đổi, đầu ra bộ thực thi, giá trị cây, so khớp cây ↔ bộ thực thi)."""
    prediction: dict[str, Any] | None
    """Output Contract của truy vấn chuẩn (``question_id`` = mã ca) để TV5 chấm; ``None`` khi không chạy được."""


def _numeric_answer(out: dict[str, Any]) -> float | None:
    if out.get("status") != "ok":
        return None
    if out.get("value") is not None:
        return float(out["value"])
    return None


def run_case(case: dict[str, Any], store: FactStore, *, default_question_date: str | None = None,
             cell_resolver: Callable[[str], tuple[float, str]] | None = None,
             rel_tol: float = 1e-9, abs_tol: float = 1e-6) -> DiagnosticRun:
    """Chạy một ca chẩn đoán. Không ném lỗi: mọi lỗi được ghi vào báo cáo của ca."""
    case_id = str(case.get("id") or case.get("question_id"))
    qdate = case.get("question_date") or default_question_date
    record: dict[str, Any] = {
        "id": case_id,
        "origin_split": case.get("origin_split"),
        "origin_job_id": case.get("origin_job_id"),
        "question_date": qdate,
        "question_date_source": "case" if case.get("question_date") else ("default" if qdate else "none"),
        "runner_version": DIAG_RUNNER_VERSION,
    }
    prediction = None

    canonical = case.get("canonical_query")
    if canonical is None and isinstance(case.get("gold_query"), dict) and "metric" in case["gold_query"]:
        canonical = case["gold_query"]  # sổ cũ ghi truy vấn chỉ số vào gold_query
    conv: dict[str, Any] = {"status": "missing"}
    if canonical is not None:
        try:
            c_json = annotator_to_c(canonical)
            request = parse_request(c_json, as_of=qdate)
        except AnnotationError as exc:
            conv = {"status": "annotation_error", "error": str(exc)}
        except CLanguageError as exc:
            status = "malformed" if exc.category == "malformed" else "not_expressible"
            conv = {"status": status, "category": exc.category, "error": str(exc)}
        else:
            conv = {"status": "ok", "c_request": request.to_dict(), "c_outcome": outcome_of(request)}
            out = run_request(store, request, question=str(case.get("question", "")), question_id=case_id,
                              question_date=qdate, pipeline=DIAG_PIPELINE,
                              extra_details={"c_outcome": outcome_of(request), "diagnostic": True,
                                             "origin_job_id": case.get("origin_job_id")})
            prediction = out.to_dict()
            conv["contract_errors"] = validate_output_contract(out)
            record["executor"] = {"status": prediction["status"], "answer_type": prediction["answer_type"],
                                  "metric": prediction["metric"], "ticker": prediction.get("ticker"),
                                  "period": prediction.get("period"), "value": prediction.get("value"),
                                  "unit": prediction.get("unit"),
                                  "warning_codes": sorted({w["code"] for w in prediction.get("warnings", [])})}
    record["conversion"] = conv

    tree = case.get("gold_query")
    if isinstance(tree, dict) and "op" in tree and "metric" not in tree:
        used: list[dict[str, Any]] = []
        resolver = cell_resolver or store_cell_resolver(store, qdate)
        try:
            value = evaluate_tree(tree, resolver, used)
            record["tree_on_data"] = {"status": "ok", "value": value, "cells": used}
        except AnnotationError as exc:
            record["tree_on_data"] = {"status": "annotation_error", "error": str(exc), "cells": used}
        except (LookupError, ZeroDivisionError) as exc:
            record["tree_on_data"] = {"status": "not_computable", "error": str(exc), "cells": used}
    else:
        record["tree_on_data"] = {"status": "missing"}

    ex = _numeric_answer(prediction) if prediction else None
    tv = record["tree_on_data"].get("value")
    if ex is not None and tv is not None:
        record["executor_vs_tree"] = {"comparable": True, "abs_diff": abs(ex - tv),
                                      "agree": math.isclose(ex, tv, rel_tol=rel_tol, abs_tol=abs_tol)}
    else:
        record["executor_vs_tree"] = {"comparable": False}
    return DiagnosticRun(record=record, prediction=prediction)


def run_register(cases: Iterable[dict[str, Any]], store_for: Callable[[dict[str, Any]], FactStore], *,
                 default_question_date: str | None = None,
                 cell_resolver: Callable[[str], tuple[float, str]] | None = None,
                 only_annotated: bool = True) -> list[DiagnosticRun]:
    """Chạy cả sổ. Mặc định bỏ ca ``pending_annotation`` (chưa có truy vấn chuẩn) nhưng vẫn ghi lại."""
    runs = []
    for case in cases:
        if only_annotated and case.get("status") == "pending_annotation":
            runs.append(DiagnosticRun(record={"id": case.get("id"), "skipped": "pending_annotation"},
                                      prediction=None))
            continue
        runs.append(run_case(case, store_for(case), default_question_date=default_question_date,
                             cell_resolver=cell_resolver))
    return runs


def summarize(runs: list[DiagnosticRun]) -> dict[str, Any]:
    """Đếm theo trạng thái chuyển đổi / cây — không chấm đúng sai (việc của TV5)."""
    def count(values: Iterable[str]) -> dict[str, int]:
        out: dict[str, int] = {}
        for v in values:
            out[v] = out.get(v, 0) + 1
        return dict(sorted(out.items()))

    done = [r.record for r in runs if "skipped" not in r.record]
    return {
        "runner_version": DIAG_RUNNER_VERSION,
        "cases": len(runs),
        "skipped_pending": len(runs) - len(done),
        "conversion": count(r["conversion"]["status"] for r in done),
        "executor_status": count(r["executor"]["status"] for r in done if "executor" in r),
        "tree_on_data": count(r["tree_on_data"]["status"] for r in done),
        "executor_vs_tree_disagree": [r["id"] for r in done
                                      if r["executor_vs_tree"].get("comparable") and not r["executor_vs_tree"]["agree"]],
        "kinds": list(KINDS),
    }
