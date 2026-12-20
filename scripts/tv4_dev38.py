"""Build an in-memory Dev-only candidate. Never modify Phase 2 inputs or historical Gold."""
import ast
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from .reconcile_phase4_gold import calculate
else:
    from reconcile_phase4_gold import calculate

from fin_assistant.devset import DevStores
from fin_assistant.method_c.diagnostics import store_cell_resolver

ROOT = Path(__file__).resolve().parents[1]
CELLS = ROOT / "benchmark/phase2/source-cells.json"
CASES = ROOT / "benchmark/dev/phase2/real-cases.json"
PDF_SHA = "ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7"
# Page 6 of the Q4 consolidated statement. Row 60 = row 61 + signed row 62.
CORRECTIONS = {
    "HPG_npat23": (6800388351081, 6800388315081, "60; FY2023"),
    "HPG_npat_parent23": (6835604334356, 6835064334356, "61; FY2023"),
    "HPG_npat_parent24": (12010960895869, 12019599565869, "61; FY2024"),
}


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def value(case, inputs):
    return calculate(ast.parse(case["gold"]["formula"], mode="eval").body, inputs)


def matches(case, result):
    g = case["gold"]
    return math.isclose(result, g["value"], abs_tol=g["abs_tol"], rel_tol=g["rel_tol"])


def fixed_dev38(corrected):
    cells = json.loads(CELLS.read_bytes())
    cases = json.loads(CASES.read_bytes())
    index = {c["id"]: c for c in cells}
    if len(index) != 80 or len(cases) != 38:
        raise ValueError("Unexpected Dev version")
    for key, (before, after, locator) in CORRECTIONS.items():
        cell = index[key]
        ref = cell["source_ref"]
        if (ref["document_sha256"], ref["page"], ref["cell"], int(cell["value_vnd"])) != (
                PDF_SHA, 6, locator, before):
            raise ValueError("Recheck source version: " + key)
        if corrected:
            cell["value"] = cell["value_vnd"] = str(after)
            cell.pop("snapshot_comparison_review", None)
            cell["verification"] = "tv4_pdf_proposal_20261220"
    changed = []
    for q in cases:
        if not matches(q, value(q, q["inputs"])):
            raise ValueError("Original Gold inconsistent: " + q["id"])
        inputs = {index[k]["key"]: int(index[k]["value_vnd"]) for k in q["source_cell_ids"]}
        if inputs != q["inputs"]:
            if not corrected or any(
                inputs[k] != v and q["tickers"][0] + "_" + k not in CORRECTIONS
                for k, v in q["inputs"].items()
            ):
                raise ValueError("Unexplained input change: " + q["id"])
            changed.append(q["id"])
            q["inputs"] = inputs
            q["gold"]["value"] = value(q, inputs)
    meta = dict(source_sha256=digest(cells), cases_sha256=digest(cases),
                hpg_pdf_sha256=PDF_SHA, changed=changed)
    return DevStores(cells).real, cases, meta


def replay(store, cases):
    results = []
    for q in cases:
        resolve = store_cell_resolver(store, q["question_date"])
        inputs = {key.split("_", 1)[1]: resolve(key)[0] for key in q["source_cell_ids"]}
        actual = value(q, inputs)
        results.append(dict(id=q["id"], inputs_match=inputs == q["inputs"],
                            value=actual, within_tolerance=matches(q, actual)))
    return results


if __name__ == "__main__":
    import pandas as pd
    from fin_assistant.etl.pilot_etl import load_vn30_reference, DEFAULT_VN30_PATH
    from fin_assistant.etl.semantic_adapter import build_fact_store

    pdf = ROOT / "benchmark/phase1/sources/HPG_2024Q4.pdf"
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("Unexpected HPG PDF")
    path = ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != json.loads(
            (path.parent / "manifest.json").read_bytes())["files"][path.name]["sha256"]:
        raise ValueError("Unexpected Snapshot")
    snapshot = build_fact_store(pd.read_csv(path), load_vn30_reference(ROOT / DEFAULT_VN30_PATH))
    old, original, _ = fixed_dev38(False)
    revised, proposal, meta = fixed_dev38(True)
    print(meta)
    for source, store in [("snapshot", snapshot), ("legacy", old), ("pdf-candidate", revised)]:
        for name, gold in [("legacy", original), ("candidate", proposal)]:
            rows = replay(store, gold)
            print(source, name, "within tolerance", sum(r["within_tolerance"] for r in rows),
                  "identical inputs", sum(r["inputs_match"] for r in rows),
                  "outside", [r["id"] for r in rows if not r["within_tolerance"]])
