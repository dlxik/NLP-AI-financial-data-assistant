"""TV5: classify reviewed Phase 3 diagnostic cases without changing sealed Gold."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import replace
from typing import Any, Mapping, Sequence

from fin_assistant.pipelines.contract import validate_output_contract

from .models import GoldCase
from .scorer import score_case


def _index(rows: Sequence[Mapping[str, Any]], key: str, name: str) -> dict[str, Mapping[str, Any]]:
    indexed: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping) or not isinstance(row.get(key), str) or not row[key]:
            raise ValueError(f"malformed {name} {key}")
        if row[key] in indexed:
            raise ValueError(f"duplicate {name} {key}: {row[key]}")
        indexed[row[key]] = row
    return indexed


def _correct(gold: GoldCase, prediction: Any) -> bool:
    if not isinstance(prediction, Mapping):
        return False
    try:
        return not validate_output_contract(dict(prediction)) and score_case(gold, prediction).behavior_correct
    except (TypeError, ValueError, KeyError, AttributeError):
        return False


def classify_diagnostics(
    gold_cases: Sequence[GoldCase],
    plan: Mapping[str, Any],
    collected: Sequence[Mapping[str, Any]],
    register: Sequence[Mapping[str, Any]],
    records: Sequence[Mapping[str, Any]],
    predictions: Sequence[Mapping[str, Any]],
    *,
    origin_log_sha256: str,
) -> dict[str, Any]:
    """Use only independently reviewed cases linked to a failed original job.

    A successful canonical query localizes the failure upstream of the shared
    executor. A failed query plus a Gold-matching arithmetic tree localizes it
    to formula/execution. Other cases remain explicitly unresolved.
    """
    gold_by_id = {g.question_id: g for g in gold_cases}
    if len(gold_by_id) != len(gold_cases) or not gold_by_id:
        raise ValueError("Gold IDs must be unique and nonempty")
    jobs = _index(plan.get("jobs", []), "job_id", "plan")
    rows = _index(collected, "job_id", "collected")
    if set(jobs) != set(rows):
        raise ValueError("collected jobs must match plan")
    for job_id, job in jobs.items():
        if any(rows[job_id].get(field) != job.get(field)
               for field in ("question_id", "method", "mode", "run", "seed")):
            raise ValueError(f"collected job identity changed: {job_id}")
    cases = _index(register, "id", "diagnostic register")
    run_records = _index(records, "id", "diagnostic record")
    diag_predictions = _index(predictions, "question_id", "diagnostic prediction")
    if set(run_records) - set(cases) or set(diag_predictions) - set(cases):
        raise ValueError("diagnostic output references unknown case")
    if not isinstance(origin_log_sha256, str) or len(origin_log_sha256) != 64:
        raise ValueError("origin log hash is required")

    details: list[dict[str, Any]] = []
    by_method: dict[str, Counter[str]] = defaultdict(Counter)
    by_family: dict[str, Counter[str]] = defaultdict(Counter)
    for case_id, case in cases.items():
        job_id = case.get("origin_job_id")
        if job_id not in jobs or case.get("origin_log_sha256") != origin_log_sha256:
            raise ValueError(f"diagnostic provenance mismatch: {case_id}")
        job, original = jobs[job_id], rows[job_id]
        qid = job.get("question_id")
        if qid not in gold_by_id:
            raise ValueError(f"diagnostic references unknown Gold question: {case_id}")
        gold = gold_by_id[qid]
        original_ok = (original.get("collection_status") == "collected"
                       and _correct(gold, original.get("output")))
        record = run_records.get(case_id)
        if case.get("status") != "reviewed":
            category = "unreviewed"
        elif (not case.get("reviewed_by") or not case.get("annotated_by")
              or case["reviewed_by"] == case["annotated_by"]):
            raise ValueError(f"diagnostic needs independent review: {case_id}")
        elif (not isinstance(case.get("canonical_query"), Mapping)
              or not isinstance(case.get("gold_query"), Mapping)
              or not case.get("source_cell_ids") or "expected_result" not in case):
            raise ValueError(f"diagnostic review is incomplete: {case_id}")
        elif original_ok:
            category = "not_original_error"
        elif record is None or record.get("skipped"):
            category = "missing_diagnostic_run"
        else:
            conversion = record.get("conversion") or {}
            conversion_status = conversion.get("status")
            if conversion_status == "not_expressible":
                category = "not_expressible"
            elif conversion_status != "ok":
                category = "annotation_or_conversion_error"
            elif _correct(replace(gold, question_id=case_id), diag_predictions.get(case_id)):
                category = "question_understanding_or_generation"
            elif gold.status != "ok":
                # Action cases have no numeric tree. A failed clarify/other action
                # must not be misreported as an arithmetic or data problem.
                category = "action_output_mismatch"
            else:
                tree = record.get("tree_on_data") or {}
                value = tree.get("value")
                if (tree.get("status") != "ok" or gold.status != "ok" or gold.value is None
                        or isinstance(value, bool) or not isinstance(value, (int, float))
                        or not math.isfinite(float(value))):
                    category = "unresolved_execution_or_data"
                elif math.isclose(float(value), gold.value, abs_tol=gold.abs_tol, rel_tol=gold.rel_tol):
                    category = "formula_or_executor"
                else:
                    category = "data_or_gold_mismatch"
        method = str(job.get("method"))
        family = gold.family or "__unlabeled__"
        by_method[method][category] += 1
        by_family[family][category] += 1
        details.append({"diagnostic_id": case_id, "origin_job_id": job_id, "method": method,
                        "family": family, "category": category})
    return {
        "report_version": "phase3-tv5-diagnostics-v1",
        "reviewed_count": sum(c.get("status") == "reviewed" for c in cases.values()),
        "case_count": len(cases),
        "categories": dict(sorted(Counter(d["category"] for d in details).items())),
        "by_method": {k: dict(sorted(v.items())) for k, v in sorted(by_method.items())},
        "by_family": {k: dict(sorted(v.items())) for k, v in sorted(by_family.items())},
        "cases": details,
    }
