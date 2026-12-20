"""Reconcile prior replay with sealed inputs. Private outputs only."""
import hashlib
import json
from collections import Counter
from zipfile import ZipFile

from build_tv4_phase4 import FACTS, ROOT, WORK, digest, write

REPLAY = WORK.parent / "slide12-replay-001"
KEEPER = ROOT / "benchmark/test/phase2/v2/tv4-tv5-test-gold-v2-handoff.zip"


def load(path):
    return json.loads(path.read_bytes())


def first_difference(job, gold):
    """First observable discrepancy in a fixed order, not a causal inference."""
    if job["collection_status"] == "execution_error":
        return "execution_error"
    out = job["output"] or {}
    for key in ("status", "ticker", "period"):
        if out.get(key) != gold[key]:
            return key + ":" + str(out.get(key))
    if out.get("metric") in (None, "", "unresolved"):
        return "metric"
    if gold["status"] == "ok":
        if out.get("unit") != gold["unit"]:
            return "unit"
        if out.get("value") is None or abs(out["value"] - gold["value"]) > gold["abs_tol"]:
            return "value"
    return "review_contract_and_candidates"


def main():
    audit = load(WORK.parent / "gold-reconciliation-v2.json")
    plan = load(REPLAY / "input/plan.json")
    if digest(FACTS) != audit["snapshot_sha256"] or digest(REPLAY / "input/facts.csv") != digest(FACTS):
        raise ValueError("Snapshot mismatch")
    if digest(REPLAY / "score-final.json") != load(REPLAY / "progress.json")["report_sha256"]:
        raise ValueError("Replay score mismatch")
    with ZipFile(KEEPER) as z:
        for name, expected in audit["keeper_sha256"].items():
            if hashlib.sha256(z.read(name)).hexdigest() != expected:
                raise ValueError(name)
        questions = {q["id"]: q for q in json.loads(z.read("keeper/questions.json"))}
        if z.read("runner/questions.for-runner.json") != (REPLAY / "input/questions.for-runner.json").read_bytes():
            raise ValueError("Runner questions mismatch")
    for key in ("questions", "gold"):
        if plan[key + "_sha256"] != audit["keeper_sha256"][f"keeper/{key}.json"]:
            raise ValueError(key)
    gold = {g["question_id"]: g for g in load(REPLAY / "gold.json")}
    cases = {c["question_id"]: c for c in audit["cases"]}
    if len(cases) != 42 or cases.keys() != questions.keys() or cases.keys() != gold.keys():
        raise ValueError("Question IDs")
    remaining = {job["job_id"]: job for job in plan["jobs"]}
    if len(remaining) != 798:
        raise ValueError("Job count")
    grouped = {qid: [] for qid in cases}
    for line in (REPLAY / "collected.jsonl").read_bytes().splitlines():
        job = json.loads(line)
        expected = remaining.pop(job["job_id"])
        if any(job[k] != v for k, v in expected.items()):
            raise ValueError(job["job_id"])
        qid = job["question_id"]
        out = job["output"] or {}
        grouped[qid].append(dict(job=job["job_id"], method=job["method"], mode=job["mode"],
                                 seed=job["seed"], first=first_difference(job, gold[qid]),
                                 error=job.get("error_type"), formula=out.get("formula"),
                                 sources=[i.get("source_ref") for i in out.get("inputs") or []]))
    if remaining:
        raise ValueError("Incomplete replay")
    cells = {}
    for qid, c in cases.items():
        q = questions[qid]
        c.update(family=q["family_id"], period=q["period"], ticker=gold[qid]["ticker"],
                 expected=gold[qid], jobs=grouped[qid])
        expected_refs = {cell["source_ref"] for cell in c.get("cells", {}).values()}
        for result in c["jobs"]:
            result["first_observed"] = result["first"]
            if (result["method"] == "C" and result["sources"] and expected_refs
                    and expected_refs.isdisjoint(result["sources"])):
                result["first_observed"] = "no_common_source"
        if c["audit_status"] == "action":
            continue
        for key, ref in zip(q["source_cell_ids"], q["source_refs"], strict=True):
            value = q["inputs"][key.split("_", 1)[1]]
            actual = c["cells"].get(key)
            state = "missing" if actual is None else "match" if actual["value"] == value else "different"
            row = dict(cell_id=key, reference=ref, expected=value, snapshot=actual, state=state)
            if key not in cells:
                cells[key] = dict(**row, affected=[])
            if any(cells[key][k] != v for k, v in row.items()):
                raise ValueError("Conflicting source: " + key)
            cells[key]["affected"].append(qid)
    out = WORK / "audit"
    write(out / "cases.json", list(cases.values()))
    write(out / "cells.json", list(cells.values()))
    write(out / "chi.json", [dict(ticker=k.split("_")[0], item_period=k.split("_", 1)[1],
          source=v["reference"], snapshot_ref=(v["snapshot"] or {}).get("source_ref"),
          state=v["state"], affected_count=len(v["affected"]))
          for k, v in cells.items() if v["state"] != "match"])
    summary = dict(cases=Counter(c["audit_status"] for c in cases.values()),
                   cells=Counter(c["state"] for c in cells.values()),
                   aligned_c_repair=Counter(job["first"] for c in cases.values()
                   if c["audit_status"] == "within_tolerance" for job in c["jobs"]
                   if job["method"] == "C" and job["mode"] == "repair"))
    write(out / "summary.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
