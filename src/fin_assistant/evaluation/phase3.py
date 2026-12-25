"""Independent Phase 3 scoring of collected jobs; never flatten runs into questions."""

from __future__ import annotations

import random
import statistics
from collections import Counter, defaultdict
from typing import Any, Callable, Mapping, Sequence

from .models import CaseScore, GoldCase, ScoreSummary
from .scorer import score_case
from fin_assistant.pipelines.contract import CONTRACT_VERSION, validate_output_contract


def _rejected(gold: GoldCase, reason: str) -> CaseScore:
    return CaseScore(
        question_id=gold.question_id,
        expected_status=gold.status,
        predicted_status=None,
        answered=False,
        wrong_answer=False,
        behavior_correct=False,
        silent_wrong=False,
        unnecessary_clarification=False,
        specific_warning_present=False,
        row_total=len(gold.rows),
        errors=(reason,),
    )


def _rates(cases: Sequence[CaseScore]) -> dict[str, float | None]:
    n = len(cases)
    a = sum(c.answered for c in cases)
    w = sum(c.wrong_answer for c in cases)
    return {
        "answer_rate": a / n if n else None,
        "wrong_among_answered": w / a if a else None,
        "overall_correct": (a - w) / n if n else None,
        "silent_wrong_rate": sum(c.silent_wrong for c in cases) / n if n else None,
        "behavior_accuracy": sum(c.behavior_correct for c in cases) / n if n else None,
    }


def _mean_and_variance(values: Sequence[float | None]) -> dict[str, float | None]:
    usable = [v for v in values if v is not None]
    return {
        "mean": statistics.mean(usable) if usable else None,
        "sample_variance": statistics.variance(usable) if len(usable) > 1 else None,
    }


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    position = (len(sorted_values) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)


def evaluate_phase3(
    gold_cases: Sequence[GoldCase],
    plan: Mapping[str, Any],
    collected: Sequence[Mapping[str, Any]],
    *,
    pairs: Mapping[str, Sequence[str]] | None = None,
    contrast_pairs: Mapping[str, Sequence[str]] | None = None,
    bootstrap_draws: int = 2000,
    bootstrap_seed: int = 20261207,
    case_scorer: Callable[[GoldCase, Mapping[str, Any] | None], CaseScore] = score_case,
    report_version: str = "phase3-tv5-v1.2",
    pipeline_by_method: Mapping[str, str] | None = None,
    decision_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Score each planned job, then paired-cluster bootstrap questions by family.

    Invalid, failed and missing jobs remain in every run denominator. The same
    sampled families are used for every method/mode in each bootstrap draw.
    """
    if bootstrap_draws < 1:
        raise ValueError("bootstrap_draws must be positive")
    gold_by_id = {g.question_id: g for g in gold_cases}
    if len(gold_by_id) != len(gold_cases) or not gold_by_id:
        raise ValueError("Gold question IDs must be nonempty and unique")
    jobs = plan.get("jobs")
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("plan.jobs must be a nonempty list")
    job_by_id = {j.get("job_id"): j for j in jobs if isinstance(j, Mapping)}
    if len(job_by_id) != len(jobs) or None in job_by_id:
        raise ValueError("plan has malformed or duplicate job IDs")
    if {j.get("question_id") for j in jobs} != set(gold_by_id):
        raise ValueError("plan questions do not match Gold")
    rows = {r.get("job_id"): r for r in collected if isinstance(r, Mapping)}
    if len(rows) != len(collected) or set(rows) != set(job_by_id):
        raise ValueError("collected jobs must match plan exactly, including missing records")

    pair_ids = pairs or {}
    opposite_ids = contrast_pairs or {}
    for kind, definitions in (("consistency", pair_ids), ("contrast", opposite_ids)):
        for name, ids in definitions.items():
            if (not isinstance(name, str) or not isinstance(ids, (list, tuple)) or len(ids) != 2
                    or ids[0] == ids[1] or any(i not in gold_by_id for i in ids)):
                label = "pair" if kind == "consistency" else "contrast pair"
                raise ValueError(f"invalid {label} definition: {name}")
            if kind == "contrast":
                left, right = (gold_by_id[i] for i in ids)
                if (left.status, left.value, left.unit) == (right.status, right.value, right.unit):
                    raise ValueError(f"contrast pair has identical Gold outcomes: {name}")

    run_cases: dict[tuple[str, str, int], dict[str, CaseScore]] = defaultdict(dict)
    run_counts: dict[tuple[str, str, int], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    contract_invalid: dict[tuple[str, str, int], int] = defaultdict(int)
    for job in jobs:
        row = rows[job["job_id"]]
        key = (str(job["method"]), str(job["mode"]), int(job["run"]))
        qid = str(job["question_id"])
        if qid in run_cases[key]:
            raise ValueError(f"duplicate question in run: {key}")
        for field in ("question_id", "method", "mode", "run", "seed"):
            if row.get(field) != job.get(field):
                raise ValueError(f"collected job identity changed: {job['job_id']}")
        status = row.get("collection_status")
        if status not in {"collected", "invalid_record", "execution_error", "missing_record"}:
            raise ValueError(f"unknown collection status: {status}")
        run_counts[key][status] += 1
        if status != "collected":
            case = _rejected(gold_by_id[qid], f"collection_status={status}")
        elif not isinstance(row.get("output"), Mapping):
            case = _rejected(gold_by_id[qid], "missing or malformed output")
        else:
            try:
                contract_errors = validate_output_contract(dict(row["output"]))
                if row["output"].get("contract_version") != CONTRACT_VERSION:
                    contract_errors.append("contract_version mismatch")
                expected_pipeline = (pipeline_by_method or {}).get(job["method"], job["method"])
                if row["output"].get("pipeline") != expected_pipeline:
                    contract_errors.append("pipeline mismatch")
                if contract_errors:
                    contract_invalid[key] += 1
                    case = _rejected(gold_by_id[qid], "invalid output contract")
                else:
                    case = case_scorer(gold_by_id[qid], row["output"])
            except (TypeError, ValueError, AttributeError, KeyError):
                contract_invalid[key] += 1
                case = _rejected(gold_by_id[qid], "malformed output contract")
        run_cases[key][qid] = case
        if decision_rows is not None:
            decision_rows.append({
                "job_id": job["job_id"], "question_id": qid,
                "method": job["method"], "mode": job["mode"],
                "run": job["run"], "seed": job["seed"],
                "collection_status": status, **case.to_dict(),
            })

    ordered_ids = [g.question_id for g in gold_cases]
    for key, cases in run_cases.items():
        if set(cases) != set(ordered_ids):
            raise ValueError(f"run missing scheduled questions: {key}")

    per_run: dict[str, Any] = {}
    grouped_runs: dict[tuple[str, str], list[tuple[str, str, int]]] = defaultdict(list)
    for key in sorted(run_cases):
        method, mode, run = key
        grouped_runs[(method, mode)].append(key)
        cases = run_cases[key]
        summary = ScoreSummary(tuple(cases[q] for q in ordered_ids)).to_dict()
        summary.pop("cases")  # Test IDs and answers stay out of the aggregate report.
        by_family: dict[str, Any] = {}
        for family in sorted({g.family or "__unlabeled__" for g in gold_cases}):
            family_cases = [cases[g.question_id] for g in gold_cases if (g.family or "__unlabeled__") == family]
            by_family[family] = {"N": len(family_cases), **_rates(family_cases)}
        pair_results = {name: all(cases[q].behavior_correct for q in ids) for name, ids in pair_ids.items()}
        contrast_results = {name: all(cases[q].behavior_correct for q in ids)
                            for name, ids in opposite_ids.items()}
        per_run[f"{method}/{mode}/{run}"] = {
            "summary": summary,
            "by_family": by_family,
            "collection_counts": dict(sorted(run_counts[key].items())),
            "contract_invalid_count": contract_invalid[key],
            "pair_accuracy": sum(pair_results.values()) / len(pair_results) if pair_results else None,
            "pairs_evaluated": len(pair_results),
            "contrast_pair_accuracy": sum(contrast_results.values()) / len(contrast_results)
            if contrast_results else None,
            "contrast_pairs_evaluated": len(contrast_results),
        }

    by_method_mode: dict[str, Any] = {}
    for (method, mode), keys in sorted(grouped_runs.items()):
        run_names = [f"{m}/{o}/{r}" for m, o, r in keys]
        names = ("answer_rate", "wrong_among_answered", "overall_correct", "silent_wrong_rate", "behavior_accuracy")
        by_method_mode[f"{method}/{mode}"] = {
            "runs": run_names,
            "run_count": len(keys),
            "metrics": {
                name: _mean_and_variance([_rates(list(run_cases[key].values()))[name] for key in keys])
                for name in names
            },
            "pair_accuracy": _mean_and_variance([per_run[name]["pair_accuracy"] for name in run_names]),
            "contrast_pair_accuracy": _mean_and_variance(
                [per_run[name]["contrast_pair_accuracy"] for name in run_names]),
        }

    families: dict[str, list[str]] = defaultdict(list)
    for gold in gold_cases:
        families[gold.family or "__unlabeled__"].append(gold.question_id)
    family_names = sorted(families)
    rng = random.Random(bootstrap_seed)
    rate_names = ("answer_rate", "wrong_among_answered", "overall_correct", "silent_wrong_rate", "behavior_accuracy")
    samples: dict[str, dict[str, list[float]]] = {
        name: {rate: [] for rate in rate_names} for name in by_method_mode
    }
    for _ in range(bootstrap_draws):
        sampled_ids = [qid for _family in rng.choices(family_names, k=len(family_names)) for qid in families[_family]]
        for (method, mode), keys in grouped_runs.items():
            per_run_rates = [_rates([run_cases[key][qid] for qid in sampled_ids]) for key in keys]
            for rate in rate_names:
                values = [rates[rate] for rates in per_run_rates if rates[rate] is not None]
                if values:
                    samples[f"{method}/{mode}"][rate].append(statistics.mean(values))
    bootstrap = {
        name: {
            f"{rate}_ci95": [_percentile(sorted(values), 0.025), _percentile(sorted(values), 0.975)] if values else None
            for rate, values in rates.items()
        }
        for name, rates in sorted(samples.items())
    }
    paired_differences: dict[str, Any] = {}
    for mode in sorted({mode for _, mode in grouped_runs}):
        methods = sorted(method for method, group_mode in grouped_runs if group_mode == mode)
        for index, left in enumerate(methods):
            for right in methods[index + 1:]:
                left_samples = samples[f"{left}/{mode}"]["behavior_accuracy"]
                right_samples = samples[f"{right}/{mode}"]["behavior_accuracy"]
                differences = sorted(a - b for a, b in zip(left_samples, right_samples))
                paired_differences[f"{left}-{right}/{mode}"] = {
                    "behavior_accuracy_difference_ci95": [
                        _percentile(differences, 0.025), _percentile(differences, 0.975)
                    ]
                }
    c_outcomes: Counter[str] = Counter()
    for row in collected:
        if (row.get("method") == "C" and row.get("mode") == "repair"
                and row.get("collection_status") == "collected"
                and isinstance(row.get("output"), Mapping)):
            details = row["output"].get("details")
            if isinstance(details, Mapping) and isinstance(details.get("c_outcome"), str):
                c_outcomes[details["c_outcome"]] += 1
    return {
        "report_version": report_version,
        "question_count": len(gold_cases),
        "family_count": len(family_names),
        "pair_definitions": {"consistency": len(pair_ids), "contrast": len(opposite_ids)},
        "bootstrap": {"unit": "family", "shared_draws": True, "draws": bootstrap_draws, "seed": bootstrap_seed, "by_method_mode": bootstrap, "paired_differences": paired_differences},
        "per_run": per_run,
        "by_method_mode": by_method_mode,
        "c_repair_outcome_counts": dict(sorted(c_outcomes.items())),
        "faithfulness": "not_scored_without_swap_diagnostic",
        "diagnostic_error_matrix": "not_scored_without_annotated_diagnostics",
    }
