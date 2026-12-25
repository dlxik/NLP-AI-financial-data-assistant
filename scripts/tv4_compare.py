"""Join TV5's per-job decisions by question/mode/seed without loading Gold."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

if __package__:
    from .tv4_blind import ROOT, read, save, sha, verify
    from .tv4_score_view import score_view
else:
    from tv4_blind import ROOT, read, save, sha, verify
    from tv4_score_view import score_view


def compare(folder, decisions, out, derived=None):
    summary = verify(folder)
    indexed = {}
    lines = decisions.read_bytes().splitlines()
    if derived is not None:
        lines.extend(derived.read_bytes().splitlines())
    for line in lines:
        r = json.loads(line)
        if r["job_id"] in indexed or any(type(r[k]) is not bool for k in
                ("behavior_correct", "silent_wrong", "answered", "wrong_answer")):
            raise ValueError("Duplicate or malformed decision")
        if (r["wrong_answer"] and not r["answered"]) or (r["silent_wrong"] and r["behavior_correct"]):
            raise ValueError("Inconsistent decision")
        indexed[r["job_id"]] = r
    plan, jobs = score_view(folder)
    pairs, failures = {}, []
    for job in jobs:
        d = indexed.pop(job["job_id"], None)
        if d is None or d["question_id"] != job["question_id"]:
            raise ValueError("Missing or mismatched decision")
        if job["collection_status"] != "collected" and (d["behavior_correct"] or d["answered"]):
            raise ValueError("Invalid job counted as successful")
        if not d["behavior_correct"] and not job.get("derived_from"):
            details = (job.get("output") or {}).get("details") or {}
            trace = details.get("c22_trace") or {}
            failures.append(dict(job_id=job["job_id"], observed_error=job.get("error_type"),
                first_error_step=trace.get("first_error_step"), scorer_errors=d.get("errors", []),
                reviewed_stage=None, expected_step=None, observed_step=None, source_refs=[], reviewer=None))
        if job["method"] == "B0":
            continue
        key = job["question_id"], job["mode"], job["seed"]
        pairs.setdefault(key, {})[job["method"]] = d, job
    if indexed or len(pairs) * 2 != len(plan["jobs"]) - plan["question_count"]:
        raise ValueError("Unexpected job coverage")
    rows, counts = [], {}
    for (qid, mode, seed), group in sorted(pairs.items()):
        row = dict(question_id=qid, mode=mode, seed=seed)
        for method in ("C2.1", "C2.2"):
            d, job = group[method]
            row[method + "_behavior"] = d["behavior_correct"]
            row[method + "_answer_correct"] = d["answered"] and not d["wrong_answer"]
            row[method + "_silent_wrong"] = d["silent_wrong"]
            row[method + "_status"] = job["collection_status"]
            row[method + "_derived_from"] = job.get("derived_from")
            for k in ("latency_ms", "num_llm_calls", "total_tokens", "estimated_cost_usd"):
                row[method + "_" + k] = job["execution_meta"].get(k)
        a, b = row["C2.1_behavior"], row["C2.2_behavior"]
        row["transition"] = ("both_correct" if b else "both_wrong") if a == b else (
            "improved" if b else "regressed")
        counts.setdefault(f"{mode}/{seed}", Counter())[row["transition"]] += 1
        rows.append(row)
    out.mkdir(parents=True, exist_ok=False)
    with (out / "comparison.csv").open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    save(out / "first-error-review.json", failures)
    save(out / "transitions.json", dict(kind=summary["kind"], counts=counts,
         decisions_sha256=sha(decisions), derived_sha256=sha(derived) if derived else None,
         collection_sha256=sha(folder / "collection.json")))
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("folder", "decisions", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--derived", type=Path)
    args = parser.parse_args()
    if not args.out.resolve().is_relative_to((ROOT / "runs").resolve()):
        parser.error("Keep comparisons under runs/")
    print(compare(args.folder, args.decisions, args.out, args.derived))
