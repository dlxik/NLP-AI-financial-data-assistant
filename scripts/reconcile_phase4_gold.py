"""Private post-hoc audit of sealed arithmetic against the research Snapshot.

Only the input values change. The action, formula, source scale and tolerance
remain those of the sealed keeper Gold. This is not a model score.
"""
import ast
import hashlib
import json
import math
import operator
from pathlib import Path
import sys
from zipfile import ZipFile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.method_c.diagnostics import store_cell_resolver

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def calculate(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant) and type(node.value) in (int,float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](calculate(node.left,values),calculate(node.right,values))
    raise ValueError("Unsupported keeper formula")


def main():
    folder = ROOT / "data/snapshots/v2.0"
    facts = folder / "fact_financials_vn30_v2.0.csv"
    digest = hashlib.sha256(facts.read_bytes()).hexdigest()
    manifest = json.loads((folder / "manifest.json").read_bytes())
    assert digest == manifest["files"][facts.name]["sha256"]
    store = build_fact_store(pd.read_csv(facts),load_reference_tables()[2])
    keeper = ROOT / "benchmark/test/phase2/v2"
    seal = json.loads((keeper / "tv4-test-gold-v2-seal.json").read_bytes())
    with ZipFile(keeper / "tv4-tv5-test-gold-v2-handoff.zip") as z:
        for name in ("keeper/questions.json","keeper/gold.json"):
            if hashlib.sha256(z.read(name)).hexdigest()!=seal["sealed_members_sha256"][name]:
                raise ValueError("Unexpected keeper hash")
        gold = {r["question_id"]:r for r in json.loads(z.read("keeper/gold.json"))}
        questions = json.loads(z.read("keeper/questions.json"))
    rows = []
    for q in questions:
        g = gold[q["id"]]
        row = dict(question_id=q["id"],sealed_status=g["status"],sealed_value=g.get("value"),unit=g.get("unit"))
        rows.append(row)
        if g["status"]!="ok":
            row["audit_status"]="action"
            continue
        resolve = store_cell_resolver(store,q["question_date"])
        cells = {}
        missing = []
        for cell_id in q["source_cell_ids"]:
            try:
                value, ref = resolve(cell_id)
                cells[cell_id] = dict(value=value, source_ref=ref)
            except LookupError:
                missing.append(cell_id)
        row.update(cells=cells, missing=missing, formula=g["formula"])
        if missing:
            row["audit_status"]="missing_inputs"
            continue
        expr = ast.parse(g["formula"], mode="eval").body
        if not math.isclose(calculate(expr,q["inputs"]), g["value"],abs_tol=g["abs_tol"],rel_tol=g["rel_tol"]):
            raise ValueError("Keeper source values do not reproduce Gold")
        try:
            value = calculate(expr,{c.split("_",1)[1]:r["value"] for c,r in cells.items()})
        except ZeroDivisionError:
            row["audit_status"]="undefined"
            continue
        match = math.isclose(value,g["value"],abs_tol=g["abs_tol"],rel_tol=g["rel_tol"])
        row.update(snapshot_value=value, audit_status="within_tolerance" if match else "outside_tolerance")
    from collections import Counter
    counts = dict(Counter(r["audit_status"] for r in rows))
    payload = dict(snapshot_sha256=digest, keeper_sha256=seal["sealed_members_sha256"],counts=counts,cases=rows)
    dest = ROOT / "runs/phase4/gold-reconciliation-v2.json"
    dest.parent.mkdir(exist_ok=True,parents=True)
    data = (json.dumps(payload,ensure_ascii=False,indent=2)+"\n").encode()
    if dest.exists() and dest.read_bytes()!=data:
        raise FileExistsError("Archive previous audit separately before writing")
    dest.write_bytes(data)
    print(counts)


if __name__=="__main__":
    main()
