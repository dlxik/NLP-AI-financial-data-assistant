"""Post-hoc C2: bounded compositions over catalog lookups and a screened ranking."""
from dataclasses import replace
import math

from ..pipelines.contract import AnswerType, Status, WarnCode, WarningItem
from ..semantic.catalog import METRICS
from .language import CLanguageError, CRequest, json_schema, parse_request
from .executor import run_request

VERSION = "c-query-2.0"
PROMPT = """Bạn chuyển câu hỏi BCTC thành JSON theo schema c-query-2.0.
Dùng query để tra, lọc hoặc xếp hạng. Dùng compose cho hiệu, tổng hoặc tỷ số
của hai chỉ tiêu cùng đơn vị, cùng mã, có kỳ tường minh cho từng toán hạng.
Dùng screen_rank để lọc ngưỡng rồi xếp hạng theo chính chỉ tiêu đã lọc.
Dùng clarify nếu thiếu thông tin, giữ mọi mã và kỳ đã biết. Dùng unsupported
với lý do cụ thể cho phép tính vượt phạm vi. Không sinh mã Python."""


def schema():
    result = json_schema()
    query, clarify, unsupported = result["oneOf"]
    for variant in (clarify, unsupported):
        variant["properties"].update(period={"type": "string"}, tickers={"type": "array", "items": {"type": "string"}})
    arg = {"type": "object", "required": ["metric", "period"], "additionalProperties": False,
           "properties": {"metric": {"enum": sorted(METRICS)}, "period": {"type": "string"}}}
    props = {"kind": {"const": "compose"}, "ticker": {"type": "string"},
             "operation": {"enum": ["subtract", "add", "divide"]}, "left": arg, "right": arg}
    result["oneOf"].append({"type": "object", "required": list(props), "properties": props,
                            "additionalProperties": False})
    props = dict(query["properties"], kind={"const": "screen_rank"})
    for field in ("change", "change_unit", "assumptions", "op"):
        props.pop(field)
    result["oneOf"].append({"type": "object", "required": ["kind", "metric", "period", "cmp", "threshold",
                            "order", "top_n"], "properties": props, "additionalProperties": False})
    return result


def parse(obj, *, as_of=None):
    if not isinstance(obj, dict) or obj.get("kind") not in ("compose", "screen_rank"):
        return parse_request(obj, as_of=as_of)
    if obj["kind"] == "screen_rank":
        if set(obj) - {"kind", "metric", "period", "cmp", "threshold", "order", "top_n", "universe", "tickers"}:
            raise CLanguageError("screen_rank: trường không hợp lệ")
        limit = obj.get("top_n")
        if type(obj.get("threshold")) not in (int, float) or not math.isfinite(obj["threshold"]):
            raise CLanguageError("screen_rank cần ngưỡng hữu hạn")
        if type(limit) is not int or limit < 1 or obj.get("order") not in ("asc", "desc") or not obj.get("period"):
            raise CLanguageError("screen_rank cần kỳ, thứ tự và top_n dương")
        base = {k: v for k, v in obj.items() if k not in ("top_n", "order", "kind")}
        req = parse_request(dict(base, kind="query", op="screen"), as_of=as_of)
        return replace(req, post_rank={"order": obj["order"], "top_n": limit})
    if set(obj) != {"kind", "operation", "ticker", "left", "right"} or obj["operation"] not in ("add","subtract","divide"):
        raise CLanguageError("compose cần operation, ticker, left và right")
    ticker = obj["ticker"]
    if not isinstance(ticker, str) or not ticker.strip():
        raise CLanguageError("compose cần một mã doanh nghiệp")
    operands = {}
    for key in ("left", "right"):
        arg = obj[key]
        if not isinstance(arg, dict) or set(arg) != {"metric", "period"} or not all(isinstance(v,str) and v.strip() for v in arg.values()):
            raise CLanguageError(f"{key} cần metric và period tường minh")
        operands[key] = parse_request(dict(arg, kind="query", op="lookup", ticker=ticker), as_of=as_of)
    return CRequest("compose", compose=operands, source=dict(obj, _language=VERSION))


def execute(store, request, **kwargs):
    if request.kind != "compose":
        out = run_request(store, request, **kwargs)
        if request.kind in ("unsupported", "clarify") and not out.warnings:
            from .executor import _fallback_context_from_question
            inferred_tickers, inferred_period = _fallback_context_from_question(store, kwargs["question"], request.candidates)
            ticker = out.ticker or (inferred_tickers[0] if len(inferred_tickers) == 1 else None)
            period = out.period or inferred_period
            code = WarnCode.AMBIGUOUS_QUESTION if request.kind == "clarify" else WarnCode.UNSUPPORTED_QUERY
            item = request.metric or request.category
            out = replace(out, ticker=ticker, period=period, warnings=(WarningItem(code, request.reason, ticker, period, item),))
        if request.post_rank and out.status is Status.OK:
            order = request.post_rank["order"]
            rows = sorted(out.rows, key=lambda row: row.ticker)
            rows.sort(key=lambda row: row.value, reverse=order == "desc")
            selected = tuple(rows[:request.post_rank["top_n"]])
            out = replace(out, rows=selected, message="; ".join(f"{row.ticker}: {row.value:g} {row.unit}" for row in selected))
            out.details["post_rank"] = request.post_rank
    else:
        left, right = [run_request(store, request.compose[side], **kwargs) for side in ("left","right")]
        operation = request.source["operation"]
        out = next((r for r in (left,right) if r.status is not Status.OK), None)
        if out is None:
            sign = {"add":"+","subtract":"−","divide":"/"}[operation]
            formula = f"({left.metric}@{left.period}) {sign} ({right.metric}@{right.period})"
            out = replace(left, metric=f"{left.metric}_{operation}_{right.metric}", formula=formula,
                          interpreted_query=None, inputs=left.inputs+right.inputs,
                          warnings=left.warnings+right.warnings, details={}, value=None)
            issue = None
            if left.unit != right.unit:
                issue = (WarnCode.METRIC_NOT_APPLICABLE, "Hai toán hạng khác đơn vị")
            elif operation == "divide" and right.value == 0:
                issue = (WarnCode.DENOMINATOR_NEAR_ZERO, "Mẫu số bằng 0")
            else:
                if operation == "add":
                    value = left.value + right.value
                elif operation == "subtract":
                    value = left.value - right.value
                else:
                    value = left.value / right.value
                if math.isfinite(value):
                    unit = "ratio" if operation == "divide" else ("pp" if operation == "subtract" and left.unit == "ratio" else left.unit)
                    out = replace(out, value=value, unit=unit, message=f"{formula} = {value:g} {unit}")
                else:
                    issue = (WarnCode.EXTREME_VALUE, "Kết quả vượt phạm vi hữu hạn")
            if issue:
                code,msg = issue
                message = f"{msg}: {right.ticker}, {right.period}, {right.metric}."
                warning = WarningItem(code, message, right.ticker, right.period, right.metric)
                out = replace(out, status=Status.NOT_MEANINGFUL, answer_type=AnswerType.ACTION,
                              unit=None, message=message, warnings=out.warnings+(warning,))
        out.details["composition"] = request.source
    out.details.update(kwargs.get("extra_details") or {})
    out.details["c_versions"] = {"language": VERSION, "executor": "c-exec-2.0"}
    return out
