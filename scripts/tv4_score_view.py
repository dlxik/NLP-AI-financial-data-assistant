"""Expand verified TV4 handoffs to a TV5 scoring view. No model and no Gold."""
import argparse
import json
from pathlib import Path

if __package__:
    from .tv4_blind import ROOT, PROTOCOL, encode, read, save, schedule, sha
else:
    from tv4_blind import ROOT, PROTOCOL, encode, read, save, schedule, sha

import hashlib


def score_view(folder):
    """Works on the four extracted ZIP members, after TV5 checks the ZIP digest."""
    plan = read(folder / "plan.json")
    custody = read(folder / "custody.json")
    summary = read(folder / "collection.json")
    for name in ("plan.json", "custody.json", "collected.jsonl"):
        if summary["sha256"][name] != sha(folder / name):
            raise ValueError("Hash mismatch: " + name)
    if not plan["kind"] == custody["kind"] == summary["kind"]:
        raise ValueError("Session kind mismatch")
    jobs = plan["jobs"]
    if hashlib.sha256(encode(jobs)).hexdigest() != custody["hashes"]["schedule"]:
        raise ValueError("Unexpected plan")
    rows = [json.loads(line) for line in (folder / "collected.jsonl").read_bytes().splitlines()]
    if plan["version"] == "tv4-gd4-1" and len(jobs) == len(rows) == 468:
        return plan, rows
    ids = dict.fromkeys(j["question_id"] for j in jobs)
    # Validate the full schedule without accepting the private questions.
    expected = schedule([dict(question_id=q, question=q, question_date="2000-01-01") for q in ids])
    if plan["version"] != PROTOCOL or jobs != expected:
        raise ValueError("Expected repair-only schedule")
    logical, records = [], []
    for job, row in zip(jobs, rows, strict=True):
        if any(row[k] != v for k, v in job.items()):
            raise ValueError("Mismatched physical job")
        logical.append(job)
        records.append(row)
        if job["method"] == "B0":
            continue
        n = row["execution_meta"]["num_llm_calls"]
        if type(n) is not int or not 1 <= n <= 3:
            raise ValueError("Invalid number of attempts")
        first = dict(job, mode="first_pass", max_llm_calls=1,
                     job_id=job["job_id"].replace(".repair.", ".first_pass.", 1))
        # The virtual row adds no API usage. Do not expose repaired content as the initial response.
        derived = dict(first, derived_from=job["job_id"], execution_meta={},
                       collection_status=row["collection_status"] if n == 1 else "execution_error",
                       error_type=row["error_type"] if n == 1 else "first_pass_rejected",
                       output=row["output"] if n == 1 else None, raw_response="")
        logical.append(first)
        records.append(derived)
    return dict(plan, jobs=logical, physical_jobs=len(jobs), derived_jobs=len(logical)-len(jobs)), records


def export_view(folder, out):
    plan, rows = score_view(folder)
    out.mkdir(parents=True, exist_ok=False)
    save(out / "score-plan.json", plan)
    with (out / "score-rows.jsonl").open("xb") as stream:
        for row in rows:
            stream.write(encode(row))
    save(out / "score-manifest.json", dict(collection_sha256=sha(folder / "collection.json"),
        sha256={name: sha(out / name) for name in ("score-plan.json", "score-rows.jsonl")}))
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if not args.out.resolve().is_relative_to((ROOT / "runs").resolve()):
        parser.error("Use a private output directory under runs/")
    print(export_view(args.folder, args.out), "scoring rows")
