"""C2.1: bounded arithmetic on named catalog metrics; each leaf uses the shared executor."""
import ast
from dataclasses import dataclass, replace
import math
import re

from ..pipelines.contract import AnswerType, Status, WarnCode, WarningItem
from ..semantic.catalog import METRICS
from . import v2
from .executor import run_request
from .language import CLanguageError, CRequest, parse_request

VERSION = "c-query-2.1"
PERIOD = r"(?:FY\d{4}|\d{4}Q[1-4]|(?:3|6|9|12)M\d{4}|TTM@\d{4}-\d{2}-\d{2}|\d{4}-\d{2}-\d{2})"
TOKEN = re.compile(rf"\s*(?:([a-z][a-z0-9_]*)(?:@({PERIOD}))?|([()+/,*-]))")
PROMPT = """Bạn chuyển câu hỏi BCTC tiếng Việt thành một JSON. Khi cần nhiều phép tính, dùng
{"kind":"formula","ticker":"XYZ","period":"2025Q2","formula":"(net_revenue - gross_profit) / net_revenue"}.
period là kỳ người dùng hỏi: cả năm dùng FY2025, quý hai dùng 2025Q2. Mỗi chỉ tiêu mặc định
dùng kỳ đó. Ghi chỉ tiêu@kỳ cho kỳ khác, ví dụ net_revenue - net_revenue@2024Q2.
Dấu ngoặc quyết định thứ tự. avg(x,y) là trung bình cộng hai giá trị. Giữ nguyên thứ tự tử/mẫu,
thứ tự lấy hiệu. Dùng mã chỉ tiêu nguyên văn trong danh mục. Không đặt số liệu vào biểu thức.
Khi đề nêu công thức, dịch đủ từng thành phần. Dùng query cho tra cứu đơn, screen_rank cho
lọc rồi xếp hạng, clarify cho thông tin còn thiếu, unsupported nếu thật sự ngoài khả năng.
Danh mục: """ + ", ".join(f"{m} ({v.name_vi})" for m, v in METRICS.items())


def schema():
    result = v2.schema()
    props = {"kind": {"const": "formula"}, "ticker": {"type": "string"},
             "period": {"type": "string"}, "formula": {"type": "string", "maxLength": 400}}
    result["oneOf"].append({"type": "object", "properties": props, "required": list(props),
                            "additionalProperties": False})
    return result


@dataclass(frozen=True)
class Expression:
    tree: ast.expr
    leaves: dict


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
            leaves[key] = parse_request(dict(kind="query", op="lookup", metric=name, ticker=ticker,
                                             period=label or period), as_of=as_of)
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
    if not isinstance(obj, dict) or obj.get("kind") != "formula":
        return v2.parse(obj, as_of=as_of)
    if set(obj) != {"kind", "ticker", "period", "formula"}:
        raise CLanguageError("formula cần ticker, period và formula")
    if not isinstance(obj["ticker"], str) or not re.fullmatch(r"[A-Z0-9]{1,12}", obj["ticker"]):
        raise CLanguageError("Cần một mã doanh nghiệp")
    if not isinstance(obj["period"], str) or not re.fullmatch(PERIOD, obj["period"]):
        raise CLanguageError("Cần kỳ cụ thể, ví dụ 2025Q2 hoặc FY2025")
    compiled = compile_expression(obj["formula"], obj["ticker"], obj["period"], as_of)
    if obj["period"] not in {req.source["period"] for req in compiled.leaves.values()}:
        raise CLanguageError("Kỳ kết quả phải xuất hiện trong các toán hạng")
    return CRequest("formula", period=obj["period"], tickers=(obj["ticker"],), source=obj)


class ArithmeticIssue(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def calculate(node, outputs):
    if isinstance(node, ast.Name):
        out = outputs[node.id]
        return out.value, out.unit
    average = isinstance(node, ast.Call)
    left, right = node.args if average else (node.left, node.right)
    a, ua = calculate(left, outputs)
    b, ub = calculate(right, outputs)
    if average or isinstance(node.op, (ast.Add, ast.Sub)):
        if ua != ub:
            raise ArithmeticIssue(WarnCode.METRIC_NOT_APPLICABLE, "Hai toán hạng khác đơn vị")
        value = (a+b)/2 if average else (a+b if isinstance(node.op, ast.Add) else a-b)
        unit = "pp" if not average and isinstance(node.op, ast.Sub) and ua == "ratio" else ua
    elif isinstance(node.op, ast.Div):
        if b == 0:
            raise ArithmeticIssue(WarnCode.DENOMINATOR_NEAR_ZERO, "Mẫu số bằng 0")
        if ua != ub and ub != "ratio":
            raise ArithmeticIssue(WarnCode.METRIC_NOT_APPLICABLE, "Đơn vị thương ngoài phạm vi")
        value, unit = a/b, "ratio" if ua == ub else ua
    else:
        if "ratio" not in (ua, ub):
            raise ArithmeticIssue(WarnCode.METRIC_NOT_APPLICABLE, "Phép nhân cần một tỷ lệ")
        value, unit = a*b, ub if ua == "ratio" else ua
    if not math.isfinite(value):
        raise ArithmeticIssue(WarnCode.EXTREME_VALUE, "Kết quả vượt phạm vi hữu hạn")
    return value, unit


def execute(store, request, **kwargs):
    if request.kind != "formula":
        out = v2.execute(store, request, **kwargs)
    else:
        formula = request.source["formula"]
        expr = compile_expression(formula, request.tickers[0], request.period, kwargs["question_date"])
        outputs = {k: run_request(store, leaf, **kwargs) for k, leaf in expr.leaves.items()}
        out = next((o for o in outputs.values() if o.status is not Status.OK), None)
        if out is None:
            base = next(iter(outputs.values()))
            inputs = tuple(dict.fromkeys(ref for o in outputs.values() for ref in o.inputs))
            warnings = tuple(dict.fromkeys(w for o in outputs.values() for w in o.warnings))
            out = replace(base, metric="formula", formula=formula, inputs=inputs, warnings=warnings,
                          interpreted_query=None, period=request.period, details={})
            try:
                value, unit = calculate(expr.tree, outputs)
                out = replace(out, value=value, unit=unit, message=f"{formula} = {value:g} {unit}")
            except ArithmeticIssue as exc:
                warning = WarningItem(exc.code, str(exc), out.ticker, out.period, formula)
                out = replace(out, value=None, unit=None, status=Status.NOT_MEANINGFUL, answer_type=AnswerType.ACTION,
                              message=str(exc), warnings=warnings+(warning,))
        out.details["c_request"] = request.source
        out.details.update(kwargs.get("extra_details") or {})
    out.details["c_versions"] = {"language": VERSION, "executor": "c-exec-2.1"}
    return out
