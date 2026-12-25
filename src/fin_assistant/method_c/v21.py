"""C2.1: bounded arithmetic on named catalog metrics; each leaf uses the shared executor.

Danh mục chỉ tiêu, bộ tra cứu lá và quy tắc đơn vị lấy từ C2.2, để hai phương pháp chỉ khác nhau ở cách
mô hình lập truy vấn. ``fin_assistant.c22`` import gói này nên mọi import từ C2.2 nằm trong hàm.
"""
import ast
from dataclasses import dataclass, replace
import math
import re

from ..pipelines.contract import AnswerType, Status, WarnCode, WarningItem
from . import v2
from .language import CLanguageError, CRequest

VERSION = "c-query-2.1"
EXECUTOR_VERSION = "c-exec-2.1.1"
PROMPT_VERSION = "c-prompt-2.1.1"
PERIOD = r"(?:FY\d{4}|\d{4}Q[1-4]|(?:3|6|9|12)M\d{4}|TTM@\d{4}-\d{2}-\d{2}|\d{4}-\d{2}-\d{2})"
TOKEN = re.compile(rf"\s*(?:([a-z][a-z0-9_]*)(?:@({PERIOD}))?|([()+/,*-]))")


def __getattr__(name):
    if name == "PROMPT":  # dựng khi dùng, vì prompt lấy danh mục và ví dụ từ C2.2
        from .v21_prompt import PROMPT
        return PROMPT
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def schema():
    from ..c22.schema import C22_ALLOWED_METRICS, UNITS

    result = v2.schema()
    result["oneOf"][0]["properties"]["metric"] = {"enum": list(C22_ALLOWED_METRICS)}
    props = {"kind": {"const": "formula"}, "ticker": {"type": "string"},
             "period": {"type": "string"}, "formula": {"type": "string", "maxLength": 400},
             "unit": {"enum": list(UNITS)}}
    result["oneOf"].append({"type": "object", "properties": props, "required": list(props),
                            "additionalProperties": False})
    return result


@dataclass(frozen=True)
class Expression:
    tree: ast.expr
    leaves: dict


def _lookup_step(metric, ticker, period, as_of):
    from ..c22.schema import _parse_lookup_step

    raw = {"op": "lookup", "metric": metric, "tickers": [ticker], "period": period}
    return _parse_lookup_step(raw, step_id=f"{metric}@{period}", op="lookup", unit=None, as_of=as_of)


def _balance_query(obj, as_of):
    """Bước tra cho ``query`` một mã về số dư mà C2.2 đọc thẳng từ kho; truy vấn khác trả ``None``."""
    from ..c22.schema import C22_EXTRA_METRICS, _parse_lookup_step

    if not isinstance(obj, dict) or obj.get("kind") != "query":
        return None
    metric, op = obj.get("metric"), obj.get("op") or "lookup"
    if metric in C22_EXTRA_METRICS:
        return _parse_lookup_step(obj, step_id=metric, op=op, unit=None, as_of=as_of)
    if metric == "total_liabilities" and op == "lookup" and obj.get("change") is None:
        step = _parse_lookup_step(obj, step_id=metric, op=op, unit=None, as_of=as_of)
        return step if len(step.tickers) == 1 else None
    return None


def compile_expression(source, ticker, period, as_of):
    if not isinstance(source, str) or not 0 < len(source) <= 400:
        raise CLanguageError("formula cần biểu thức tối đa 400 ký tự")
    text = source.strip()
    pos = 0
    tokens = []
    leaves = {}
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match or len(tokens) >= 64:
            raise CLanguageError("Ký hiệu ngoài ngôn ngữ hoặc biểu thức quá dài")
        name, label, symbol = match.groups()
        pos = match.end()
        if symbol:
            tokens.append(symbol)
        elif name == "avg" and not label:
            tokens.append(name)
        else:
            key = f"v{len(leaves)}"
            leaves[key] = _lookup_step(name, ticker, label or period, as_of)
            tokens.append(key)
    try:
        tree = ast.parse(" ".join(tokens), mode="eval").body
    except SyntaxError as exc:
        raise CLanguageError("Cú pháp phép tính không hợp lệ") from exc
    def validate(node):
        if isinstance(node, ast.Name) and node.id in leaves:
            return
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            children = [node.left, node.right]
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "avg"
              and len(node.args) == 2 and not node.keywords):
            children = node.args
        else:
            raise CLanguageError("Chỉ nhận chỉ tiêu, +, -, *, / và avg(x,y)")
        for child in children:
            validate(child)
    validate(tree)
    return Expression(tree, leaves)


def parse(obj, *, as_of=None):
    from ..c22.schema import C22_EXTRA_METRICS, UNITS

    if not isinstance(obj, dict) or obj.get("kind") != "formula":
        if (step := _balance_query(obj, as_of)) is not None and step.metric in C22_EXTRA_METRICS:
            return CRequest("query", metric=step.metric, period=step.period, tickers=step.tickers, source=obj)
        return v2.parse(obj, as_of=as_of)
    if set(obj) - {"unit"} != {"kind", "ticker", "period", "formula"}:
        raise CLanguageError("formula cần ticker, period và formula")
    if obj.get("unit") is not None and obj["unit"] not in UNITS:
        raise CLanguageError(f"unit phải thuộc {UNITS}")
    if not isinstance(obj["ticker"], str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9_]{0,11}", obj["ticker"]):
        raise CLanguageError("Cần một mã doanh nghiệp")
    if not isinstance(obj["period"], str) or not re.fullmatch(PERIOD, obj["period"]):
        raise CLanguageError("Cần kỳ cụ thể, ví dụ 2025Q2 hoặc FY2025")
    compiled = compile_expression(obj["formula"], obj["ticker"], obj["period"], as_of)
    if obj["period"] not in {step.period for step in compiled.leaves.values()}:
        raise CLanguageError("Kỳ kết quả phải xuất hiện trong các toán hạng")
    return CRequest("formula", period=obj["period"], tickers=(obj["ticker"],), source=obj)


class ArithmeticIssue(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


_OPS = {ast.Add: "add", ast.Sub: "subtract", ast.Mult: "multiply", ast.Div: "divide"}


def calculate(node, outputs, declared=None):
    """``declared`` là đơn vị mô hình khai cho kết quả, chỉ áp dụng ở phép ngoài cùng (``times`` cho phép chia)."""
    from ..c22.schema import calc_unit

    if isinstance(node, ast.Name):
        out = outputs[node.id]
        return out.value, out.unit
    average = isinstance(node, ast.Call)
    left, right = node.args if average else (node.left, node.right)
    a, ua = calculate(left, outputs)
    b, ub = calculate(right, outputs)
    op = "avg" if average else _OPS[type(node.op)]
    unit = calc_unit(op, ua, ub, declared)
    if op == "divide" and b == 0:
        raise ArithmeticIssue(WarnCode.DENOMINATOR_NEAR_ZERO, "Mẫu số bằng 0")
    if unit is None:
        raise ArithmeticIssue(WarnCode.METRIC_NOT_APPLICABLE, f"Không thể thực hiện '{op}' giữa {ua} và {ub}")
    if op == "divide":
        value = a/b
    else:
        value = {"avg": (a+b)/2, "add": a+b, "subtract": a-b, "multiply": a*b}[op]
    if not math.isfinite(value):
        raise ArithmeticIssue(WarnCode.EXTREME_VALUE, "Kết quả vượt phạm vi hữu hạn")
    return value, unit


def execute(store, request, **kwargs):
    from ..c22.executor import execute_lookup_step

    extra_details = kwargs.get("extra_details") or {}
    lookup_args = {k: v for k, v in kwargs.items() if k != "extra_details"}
    if (step := _balance_query(request.source, kwargs["question_date"])) is not None:
        out = execute_lookup_step(store, step, **lookup_args)
        out.details["c_request"] = request.source
        out.details.update(extra_details)
    elif request.kind != "formula":
        out = v2.execute(store, request, **kwargs)
    else:
        formula = request.source["formula"]
        expr = compile_expression(formula, request.tickers[0], request.period, kwargs["question_date"])
        outputs = {k: execute_lookup_step(store, leaf, **lookup_args) for k, leaf in expr.leaves.items()}
        out = next((o for o in outputs.values() if o.status is not Status.OK), None)
        if out is not None:  # giữ kỳ người dùng hỏi, không lấy nhãn của ô bị thiếu
            out = replace(out, period=request.period, details={})
        else:
            base = next(iter(outputs.values()))
            inputs = tuple(dict.fromkeys(ref for o in outputs.values() for ref in o.inputs))
            warnings = tuple(dict.fromkeys(w for o in outputs.values() for w in o.warnings))
            out = replace(base, metric="formula", formula=formula, inputs=inputs, warnings=warnings,
                          interpreted_query=None, period=request.period, details={})
            try:
                value, unit = calculate(expr.tree, outputs, request.source.get("unit"))
                out = replace(out, value=value, unit=unit, message=f"{formula} = {value:g} {unit}")
            except ArithmeticIssue as exc:
                warning = WarningItem(exc.code, str(exc), out.ticker, out.period, formula)
                out = replace(out, value=None, unit=None, status=Status.NOT_MEANINGFUL, answer_type=AnswerType.ACTION,
                              message=str(exc), warnings=warnings+(warning,))
        out.details["c_request"] = request.source
        out.details.update(extra_details)
    out.details["c_versions"] = {"language": VERSION, "executor": EXECUTOR_VERSION}
    return out
