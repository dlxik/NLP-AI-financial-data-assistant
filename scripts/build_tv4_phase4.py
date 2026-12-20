"""Build review drafts only. No model calls, no automatic approval."""
import ast
import csv
import hashlib
import json
import operator
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmark/dev/phase4"
WORK = ROOT / "runs/phase4/tv4-v1"
FACTS = ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
DATE = "2026-12-18"
ITEM = dict(A="total_assets", L="total_liabilities", E="equity_total", N="nci",
            T="net_income_total", P="net_income_parent")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Div: operator.truediv}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def index_facts(path=FACTS):
    manifest = json.loads((path.parent / "manifest.json").read_bytes())
    if digest(path) != manifest["files"][path.name]["sha256"]:
        raise ValueError("Snapshot hash mismatch")
    index = {}
    for r in read_csv(path):
        if (r["item_code"] not in ITEM.values() or r["consolidation_scope"] != "consolidated"
                or not r["as_of_date"] or r["as_of_date"] > DATE):
            continue
        if (r["period_type"], r["fiscal_quarter"]) != (
                ("FY", "0") if r["item_type"] == "flow" else ("Q", "4")):
            continue
        key = (r["ticker"], int(r["fiscal_year"]), r["item_code"])
        old = index.get(key)
        if old and old["as_of_date"] == r["as_of_date"]:
            raise ValueError(f"Review competing versions for {key}")
        if not old or old["as_of_date"] < r["as_of_date"]:
            if r["unit"] != "VND" or not r["source_ref"] or not r["source_report_id"]:
                raise ValueError(key)
            index[key] = r
    return index


def number(x):
    return None if x is None else int(x) if x.denominator == 1 else float(x)


def solve(task, index):
    cells, steps = {}, []
    ticker, year = task["ticker"], int(task["year"])

    def visit(node):
        if isinstance(node, ast.Name):
            name = node.id
            if len(name) != 2 or name[0] not in ITEM or name[1] not in "0123":
                raise ValueError(name)
            code, y = ITEM[name[0]], year - int(name[1])
            row = index.get((ticker, y, code))
            cells[name] = row or dict(missing=True, ticker=ticker, fiscal_year=y, item_code=code)
            return (Fraction(row["value"]) if row else None), 1
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return Fraction(node.value), 0
        if not isinstance(node, ast.BinOp) or type(node.op) not in OPS:
            raise ValueError("Unsupported formula")
        a, ad = visit(node.left)
        b, bd = visit(node.right)
        if isinstance(node.op, ast.Div):
            dim = ad - bd
            if b == 0:
                raise ZeroDivisionError(task["id"])
        elif ad == bd:
            dim = ad
        else:
            raise ValueError("Mixed units")
        result = None if a is None or b is None else OPS[type(node.op)](a, b)
        steps.append(dict(expression=ast.unparse(node), value=number(result),
                          unit="VND" if dim else "ratio"))
        return result, dim

    formula = task["formula"]
    if formula:
        value, dimension = visit(ast.parse(formula, mode="eval").body)
        unit = task["unit"]
        if unit not in ("VND", "ratio", "pp", "times") or dimension != int(unit == "VND"):
            raise ValueError("Unexpected output unit")
        if steps:
            steps[-1]["unit"] = unit
        status = "missing_data" if value is None else "ok"
    else:
        status, value, unit = "needs_clarification", None, None
    if status != task["status"]:
        raise ValueError(f"Review {task['id']} expected {task['status']}, found {status}")
    gold = dict(question_id=task["id"], family=task["family_id"], ticker=ticker,
                period=f"FY{year}", metric=None, status=status,
                answer_type="single" if status == "ok" else "action",
                value=number(value), unit=unit if status == "ok" else None,
                abs_tol=1 if unit == "VND" else 1e-10, rel_tol=0,
                required_candidates=["roe_ttm", "roe_total"] if not formula else [],
                required_warning_codes=[])
    return dict(gold=gold, cells=cells, formula=formula, steps=steps,
                display_pp=number(value * 100) if unit == "pp" and value is not None else None)


def build(tasks, size, out):
    if not out.resolve().is_relative_to(WORK.resolve()):
        raise ValueError("Use a private working directory")
    counts = Counter(t["family_id"] for t in tasks)
    if len(counts) != 9 or set(counts.values()) != {size}:
        raise ValueError("Family coverage")
    for key in ("id", "question"):
        if len(set(t[key] for t in tasks)) != len(tasks):
            raise ValueError(key)
    index = index_facts()
    solutions = [solve(t, index) for t in tasks]
    questions = [dict(question_id=t["id"], question=t["question"], question_date=DATE)
                 for t in tasks]
    files = {"questions.for-runner.json": questions, "gold.json": [s["gold"] for s in solutions],
             "solutions.json": solutions}
    for filename, data in files.items():
        write(out / filename, data)
    write(out / "manifest.json", dict(stage="draft", snapshot_sha256=digest(FACTS),
          counts=dict(Counter(s["gold"]["status"] for s in solutions)),
          sha256={f: digest(out / f) for f in files}))
    return solutions


if __name__ == "__main__":
    rows = read_csv(BASE / "tasks.csv")
    build(rows, 3, WORK / "dev-v1.1")
    print((WORK / "dev-v1.1/manifest.json").read_text(encoding="utf8"))
