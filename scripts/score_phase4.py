"""TV5 Phase 4 scoring from immutable Dev logs or a TV4 blind session.

Gold and per-job decisions stay under ignored runs/. This command never calls
an LLM and never changes historical Phase 3 reports.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RUNS = (ROOT / "runs").resolve()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.evaluation.phase4_policy import (  # noqa: E402
    _exact_vnd_equal, evaluate_phase4, phase4_gold_from_dict,
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def gold_cases(path: Path | None, dev_zip: Path | None, dev38_source: str | None):
    if sum(x is not None for x in (path, dev_zip, dev38_source)) != 1:
        raise ValueError("Choose exactly one of --gold, --dev-zip, --dev38-source")
    if path is not None:
        raw = read_json(path)
        source_hash = digest(path)
    elif dev_zip is not None:
        with ZipFile(dev_zip) as archive:
            raw_bytes = archive.read("gold.json")
        raw = json.loads(raw_bytes)
        source_hash = hashlib.sha256(raw_bytes).hexdigest()
    else:
        from scripts.tv4_dev38 import fixed_dev38
        from fin_assistant.pipelines.adapters import dev_case_to_gold_dict

        _, cases, meta = fixed_dev38(dev38_source == "pdf-candidate")
        raw = [dev_case_to_gold_dict(case) for case in cases]
        source_hash = meta["cases_sha256"]
    if not isinstance(raw, list) or not raw:
        raise ValueError("Gold must be a nonempty JSON array")
    cases = [phase4_gold_from_dict(item) for item in raw]
    if len({case.question_id for case in cases}) != len(cases):
        raise ValueError("Duplicate Gold question_id")
    return cases, source_hash


def blind_protocol(folder: Path):
    plan_path = folder / "plan.json"
    collected_path = folder / "collected.jsonl"
    plan = read_json(plan_path)
    collected = read_jsonl(collected_path)
    custody = read_json(folder / "custody.json")
    collection = read_json(folder / "collection.json")
    expected = collection.get("sha256", {})
    for name, path in (("plan.json", plan_path), ("collected.jsonl", collected_path)):
        if digest(path) != expected.get(name):
            raise ValueError(f"Blind session hash mismatch: {name}")
    jobs = plan.get("jobs", [])
    encoded = (json.dumps(jobs, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()
    if hashlib.sha256(encoded).hexdigest() != custody.get("hashes", {}).get("schedule"):
        raise ValueError("Blind schedule differs from custody")
    return plan, collected, {"plan": digest(plan_path), "collected": digest(collected_path)}


def dev_protocol(folder: Path, cases):
    summary_path = folder / "eval_summary.json"
    summary = read_json(summary_path)
    ids = [case.question_id for case in cases]
    if summary.get("question_count") != len(ids):
        raise ValueError("Dev run question count differs from Gold")
    jobs, collected = [], []
    run_numbers = defaultdict(int)
    for descriptor in summary.get("runs", []):
        method, mode, seed = descriptor["method"], descriptor["mode"], descriptor["seed"]
        run_numbers[(method, mode)] += 1
        run = run_numbers[(method, mode)]
        tag = f"{method.lower().replace('.', '_')}_{mode}" + (f"_s{seed}" if seed is not None else "")
        preds = read_jsonl(folder / f"predictions_{tag}.jsonl")
        traces = read_jsonl(folder / f"per_step_traces_{tag}.jsonl")
        if len(preds) != len(ids) or len(traces) != len(ids):
            raise ValueError(f"Incomplete Dev log: {tag}")
        for qid, pred, trace in zip(ids, preds, traces, strict=True):
            if trace.get("question_id") != qid or (pred is not None and pred.get("question_id") != qid):
                raise ValueError(f"Dev log order or identity differs from Gold: {tag}/{qid}")
            job = {"job_id": f"{method}.{mode}.{seed}.{qid}", "question_id": qid,
                   "method": method, "mode": mode, "seed": seed, "run": run}
            jobs.append(job)
            failed = pred is None or pred.get("error_type") or trace.get("error_type")
            collected.append({**job, "collection_status": "execution_error" if failed else "collected",
                              "output": None if failed else pred,
                              "execution_meta": {"num_llm_calls": trace.get("num_llm_calls"),
                                                 "latency_ms": trace.get("latency_ms")}})
    return {"jobs": jobs}, collected, {"eval_summary": digest(summary_path),
                                        "input_sha256": summary.get("input_sha256")}


def derive_first_pass(plan, collected):
    jobs = list(plan["jobs"])
    rows = list(collected)
    existing = {(j["method"], j["mode"]) for j in jobs}
    derived = 0
    for job, row in zip(plan["jobs"], collected, strict=True):
        if job["mode"] != "repair" or job["method"] == "B0" or (job["method"], "first_pass") in existing:
            continue
        first = {**job, "mode": "first_pass", "job_id": job["job_id"].replace(".repair.", ".first_pass.")}
        if first["job_id"] == job["job_id"]:
            raise ValueError("Cannot derive first-pass job ID")
        calls = (row.get("execution_meta") or {}).get("num_llm_calls")
        one_call = type(calls) is int and calls == 1
        new_row = {**row, **first}
        if not one_call:
            new_row["collection_status"] = "missing_record"
            new_row["output"] = None
        jobs.append(first)
        rows.append(new_row)
        derived += 1
    return {**plan, "jobs": jobs}, rows, derived


def numeric_match(gold, row, decision):
    output = row.get("output")
    if (gold.status != "ok" or gold.answer_type != "single" or row["collection_status"] != "collected"
            or decision["predicted_status"] != "ok" or not isinstance(output, dict)
            or output.get("question_id") != gold.question_id or output.get("status") != "ok"
            or output.get("unit") != gold.unit):
        return False
    value = output.get("value")
    if gold.unit == "VND":
        return _exact_vnd_equal(value, gold.value, abs_tol=gold.abs_tol, rel_tol=gold.rel_tol)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return False
    return math.isclose(value, gold.value, abs_tol=gold.abs_tol, rel_tol=gold.rel_tol)


def enrich(report, plan, collected, decisions, cases, *, draws, seed):
    by_gold = {case.question_id: case for case in cases}
    by_row = {row["job_id"]: row for row in collected}
    grouped = defaultdict(dict)
    family_ids = defaultdict(list)
    for case in cases:
        family_ids[case.family or "__unlabeled__"].append(case.question_id)
    for d in decisions:
        row = by_row[d["job_id"]]
        g = by_gold[d["question_id"]]
        d["numeric_value_correct"] = numeric_match(g, row, d)
        if d["predicted_status"] == "missing_data":
            output = row.get("output") or {}
            d["missing_cell_review"] = {
                "status": "requires_manual_source_check",
                "warnings": output.get("warnings", []),
                "interpreted_query": output.get("interpreted_query"),
            }
        grouped[(d["method"], d["mode"], d["run"])][d["question_id"]] = d
    for (method, mode, run), indexed in grouped.items():
        slot = report["per_run"][f"{method}/{mode}/{run}"]
        numeric = [d for qid, d in indexed.items() if by_gold[qid].status == "ok"
                   and by_gold[qid].answer_type == "single"]
        slot["numeric_total"] = len(numeric)
        slot["numeric_value_correct"] = sum(d["numeric_value_correct"] for d in numeric)
        slot["numeric_full_correct"] = sum(d["behavior_correct"] for d in numeric)
        slot["numeric_value_right_label_wrong"] = sum(d["numeric_value_correct"] and not d["behavior_correct"]
                                                         for d in numeric)
        slot["refusal_count"] = sum(d["predicted_status"] == "not_applicable" for d in indexed.values())
        slot["missing_data_count"] = sum(d["predicted_status"] == "missing_data" for d in indexed.values())
        slot["model_calls"] = sum((by_row[d["job_id"]].get("execution_meta") or {}).get("num_llm_calls") or 0
                                  for d in indexed.values())
        slot["latency_ms"] = sum((by_row[d["job_id"]].get("execution_meta") or {}).get("latency_ms") or 0
                                 for d in indexed.values())
        costs = [(by_row[d["job_id"]].get("execution_meta") or {}).get("estimated_cost_usd")
                 for d in indexed.values()]
        slot["estimated_cost_usd"] = sum(cost for cost in costs if isinstance(cost, (int, float))) \
            if any(isinstance(cost, (int, float)) for cost in costs) else None
    transitions = {}
    seeds_by_group = {(job["method"], job["mode"], job["run"]): job["seed"] for job in plan["jobs"]}
    for (method, mode, run), left in grouped.items():
        if method != "C2.1" or ("C2.2", mode, run) not in grouped:
            continue
        if seeds_by_group[("C2.1", mode, run)] != seeds_by_group[("C2.2", mode, run)]:
            raise ValueError("C2.1 and C2.2 seed mismatch in paired run")
        right = grouped[("C2.2", mode, run)]
        numeric_ids = [qid for qid in left if by_gold[qid].status == "ok"
                       and by_gold[qid].answer_type == "single"]
        transitions[f"{mode}/seed{seeds_by_group[(method, mode, run)]}"] = {
            "numeric_wrong_to_right": sum(not left[qid]["numeric_value_correct"]
                                          and right[qid]["numeric_value_correct"] for qid in numeric_ids),
            "numeric_right_to_wrong": sum(left[qid]["numeric_value_correct"]
                                          and not right[qid]["numeric_value_correct"] for qid in numeric_ids),
            "behavior_wrong_to_right": sum(not left[qid]["behavior_correct"]
                                           and right[qid]["behavior_correct"] for qid in left),
            "behavior_right_to_wrong": sum(left[qid]["behavior_correct"]
                                           and not right[qid]["behavior_correct"] for qid in left),
        }
    report["c22_vs_c21_transitions_by_run"] = transitions
    family_names = sorted(family_ids)
    rng = random.Random(seed)
    methods = sorted({(method, mode) for method, mode, _ in grouped})
    sampled = {key: {"numeric": [], "silent": []} for key in methods}
    diffs = {mode: {"numeric": [], "silent": []} for mode in ("repair", "first_pass")
             if ("C2.1", mode) in methods and ("C2.2", mode) in methods}
    b0_diff = {"numeric": [], "silent": []} if (("B0", "first_pass") in methods
                                              and ("C2.2", "repair") in methods) else None
    for _ in range(draws):
        qids = [qid for family in rng.choices(family_names, k=len(family_names)) for qid in family_ids[family]]
        rates = {}
        for key in methods:
            runs = [indexed for (method, mode, _run), indexed in grouped.items() if (method, mode) == key]
            numerics = [qid for qid in qids if by_gold[qid].status == "ok" and by_gold[qid].answer_type == "single"]
            numeric = sum(sum(indexed[qid]["numeric_value_correct"] for qid in numerics) / len(numerics)
                          for indexed in runs) / len(runs) if numerics else None
            silent = sum(sum(indexed[qid]["silent_wrong"] for qid in qids) / len(qids)
                         for indexed in runs) / len(runs)
            rates[key] = (numeric, silent)
            if numeric is not None:
                sampled[key]["numeric"].append(numeric)
            sampled[key]["silent"].append(silent)
        for mode in diffs:
            left, right = rates[("C2.1", mode)], rates[("C2.2", mode)]
            if left[0] is not None and right[0] is not None:
                diffs[mode]["numeric"].append(right[0] - left[0])
            diffs[mode]["silent"].append(right[1] - left[1])
        if b0_diff is not None:
            left, right = rates[("B0", "first_pass")], rates[("C2.2", "repair")]
            if left[0] is not None and right[0] is not None:
                b0_diff["numeric"].append(right[0] - left[0])
            b0_diff["silent"].append(right[1] - left[1])
    def ci(values):
        if not values:
            return None
        values = sorted(values)
        def at(q):
            pos = (len(values) - 1) * q
            lo = int(pos)
            hi = min(lo + 1, len(values) - 1)
            return values[lo] + (values[hi] - values[lo]) * (pos - lo)
        return [at(.025), at(.975)]
    report["phase4_bootstrap"] = {
        "unit": "family", "shared_draws": True, "draws": draws, "seed": seed,
        "by_method_mode": {f"{m}/{o}": {k + "_ci95": ci(v) for k, v in rates.items()}
                           for (m, o), rates in sampled.items()},
        "c22_minus_c21": {mode: {k + "_ci95": ci(v) for k, v in values.items()}
                          for mode, values in diffs.items()},
        "c22_repair_minus_b0": ({k + "_ci95": ci(v) for k, v in b0_diff.items()}
                                if b0_diff is not None else None),
    }
    report["numeric_definition"] = "Gold ok/single; output ok, same unit, value within Gold tolerance; labels scored separately"
    return report


def score(*, session: Path | None, dev_run: Path | None, gold: Path | None,
          dev_zip: Path | None, dev38_source: str | None, output: Path,
          expected_gold_sha256: str | None = None, draws: int = 2000, seed: int = 20261221):
    if (session is None) == (dev_run is None):
        raise ValueError("Choose exactly one of --session or --dev-run")
    output = output.resolve()
    if not output.is_relative_to(RUNS) or output.exists():
        raise ValueError("Output must be a new directory under runs/")
    cases, gold_hash = gold_cases(gold, dev_zip, dev38_source)
    if expected_gold_sha256 is not None and gold_hash != expected_gold_sha256.lower():
        raise ValueError("Gold hash differs from approved digest")
    if session is not None:
        if expected_gold_sha256 is None:
            raise ValueError("Blind scoring requires --expected-gold-sha256")
        plan, collected, provenance = blind_protocol(session)
    else:
        plan, collected, provenance = dev_protocol(dev_run, cases)
    original_job_ids = {job["job_id"] for job in plan["jobs"]}
    plan, collected, derived = derive_first_pass(plan, collected)
    decisions = []
    report = evaluate_phase4(cases, plan, collected, bootstrap_draws=draws,
                             bootstrap_seed=seed, decision_rows=decisions)
    report = enrich(report, plan, collected, decisions, cases, draws=draws, seed=seed)
    report["input_sha256"] = {"gold": gold_hash, **provenance}
    report["derived_first_pass_jobs"] = derived
    report["scorer_code_sha256"] = {
        path: digest(ROOT / path) for path in (
            "src/fin_assistant/evaluation/models.py",
            "src/fin_assistant/evaluation/scorer.py",
            "src/fin_assistant/evaluation/warnings.py",
            "src/fin_assistant/evaluation/phase3.py",
            "src/fin_assistant/evaluation/phase4_policy.py",
            "src/fin_assistant/pipelines/contract.py",
            "scripts/score_phase4.py",
        )}
    manifest_bytes = (json.dumps(report["scorer_code_sha256"], sort_keys=True,
                                 separators=(",", ":")) + "\n").encode()
    report["scorer_manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
    output.mkdir(parents=True)
    (output / "aggregate.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "decisions.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in decisions
                if d["job_id"] in original_job_ids), encoding="utf-8")
    (output / "derived-first-pass-decisions.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in decisions
                if d["job_id"] not in original_job_ids), encoding="utf-8")
    return output


def main():
    parser = argparse.ArgumentParser(description="TV5 Phase 4 scoring; private output under runs/")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--session", type=Path)
    source.add_argument("--dev-run", type=Path)
    gold = parser.add_mutually_exclusive_group(required=True)
    gold.add_argument("--gold", type=Path)
    gold.add_argument("--dev-zip", type=Path)
    gold.add_argument("--dev38-source", choices=("legacy", "pdf-candidate"))
    parser.add_argument("--expected-gold-sha256")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--draws", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261221)
    args = parser.parse_args()
    result = score(session=args.session, dev_run=args.dev_run, gold=args.gold,
                   dev_zip=args.dev_zip, dev38_source=args.dev38_source, output=args.out,
                   expected_gold_sha256=args.expected_gold_sha256,
                   draws=args.draws, seed=args.seed)
    print(result)


if __name__ == "__main__":
    main()
