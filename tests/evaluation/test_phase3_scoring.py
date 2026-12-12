from __future__ import annotations

import copy

import pytest

from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase3 import evaluate_phase3


def fixture():
    gold = [GoldCase.from_dict({
        "question_id": f"SYN_{i}", "status": "ok", "answer_type": "single",
        "metric": "synthetic_metric", "ticker": "SYN", "period": "2024Q1",
        "value": float(i), "unit": "VND", "family": f"family_{i // 2}",
    }) for i in range(4)]
    jobs = [
        {"job_id": f"{method}.first_pass.{run}.SYN_{i}", "method": method,
         "mode": "first_pass", "run": run, "seed": run, "question_id": f"SYN_{i}"}
        for method in ("A", "B") for run in (1, 2) for i in range(4)
    ]
    rows = []
    for job in jobs:
        i = int(job["question_id"].split("_")[1])
        correct = job["method"] == "A" or i < 2
        rows.append({**job, "collection_status": "collected", "output": {
            "contract_version": "0.1", "pipeline": job["method"],
            "question_id": job["question_id"], "status": "ok", "answer_type": "single",
            "metric": "synthetic_metric", "ticker": "SYN", "period": "2024Q1",
            "value": float(i if correct else 100), "unit": "VND", "warnings": [],
        }})
    return gold, {"jobs": jobs}, rows


def test_phase3_scores_each_run_and_shared_family_bootstrap():
    gold, plan, rows = fixture()
    report = evaluate_phase3(gold, plan, rows, pairs={"pair": ["SYN_0", "SYN_1"]},
                             contrast_pairs={"opposite": ["SYN_2", "SYN_3"]},
                             bootstrap_draws=50, bootstrap_seed=4)
    assert report["question_count"] == 4
    assert report["family_count"] == 2
    assert report["per_run"]["A/first_pass/1"]["summary"]["N"] == 4
    assert report["per_run"]["B/first_pass/1"]["summary"]["W"] == 2
    assert report["per_run"]["A/first_pass/1"]["pair_accuracy"] == 1
    assert report["per_run"]["A/first_pass/1"]["contrast_pair_accuracy"] == 1
    assert report["per_run"]["B/first_pass/1"]["contrast_pair_accuracy"] == 0
    assert report["pair_definitions"] == {"consistency": 1, "contrast": 1}
    assert report["by_method_mode"]["B/first_pass"]["metrics"]["overall_correct"]["mean"] == 0.5
    assert report["by_method_mode"]["B/first_pass"]["metrics"]["overall_correct"]["sample_variance"] == 0
    assert report["bootstrap"]["shared_draws"] is True
    assert report["bootstrap"]["by_method_mode"]["A/first_pass"]["behavior_accuracy_ci95"] == [1, 1]
    assert all("cases" not in run["summary"] for run in report["per_run"].values())


def test_failed_and_missing_jobs_remain_in_denominator():
    gold, plan, rows = fixture()
    rows[0]["collection_status"] = "execution_error"
    rows[0]["output"] = None
    rows[1]["collection_status"] = "missing_record"
    rows[1]["output"] = None
    rows[2]["collection_status"] = "invalid_record"
    report = evaluate_phase3(gold, plan, rows, bootstrap_draws=5)
    first = report["per_run"]["A/first_pass/1"]
    assert first["summary"]["N"] == 4
    assert first["summary"]["A"] == 1
    assert first["summary"]["W"] == 0
    assert first["collection_counts"] == {"execution_error": 1, "invalid_record": 1,
                                           "missing_record": 1, "collected": 1}


def test_rejects_changed_job_identity_or_dropped_collector_row():
    gold, plan, rows = fixture()
    with pytest.raises(ValueError, match="match plan exactly"):
        evaluate_phase3(gold, plan, rows[:-1])
    changed = copy.deepcopy(rows)
    changed[0]["seed"] = 999
    with pytest.raises(ValueError, match="identity changed"):
        evaluate_phase3(gold, plan, changed)
    with pytest.raises(ValueError, match="invalid pair"):
        evaluate_phase3(gold, plan, rows, pairs={"bad": ["SYN_0", "missing"]})
    with pytest.raises(ValueError, match="invalid contrast pair"):
        evaluate_phase3(gold, plan, rows, contrast_pairs={"bad": ["SYN_0", "missing"]})


def test_contrast_pairs_must_really_have_different_gold_outcomes():
    gold, plan, rows = fixture()
    gold[1] = GoldCase.from_dict({"question_id": "SYN_1", "status": "ok", "answer_type": "single",
                                  "metric": "synthetic_metric", "ticker": "SYN", "period": "2024Q1",
                                  "value": 0.0, "unit": "VND", "family": "family_0"})
    with pytest.raises(ValueError, match="identical Gold outcomes"):
        evaluate_phase3(gold, plan, rows, contrast_pairs={"not_opposite": ["SYN_0", "SYN_1"]})


def test_malformed_collected_output_is_wrong_not_crash():
    gold, plan, rows = fixture()
    rows[0]["output"]["warnings"] = 42
    report = evaluate_phase3(gold, plan, rows, bootstrap_draws=5)
    first = report["per_run"]["A/first_pass/1"]["summary"]
    assert first["N"] == 4
    assert first["A"] == 3


def test_wrong_pipeline_or_contract_version_is_not_accepted():
    gold, plan, rows = fixture()
    rows[0]["output"]["pipeline"] = "B"
    rows[1]["output"]["contract_version"] = "future"
    report = evaluate_phase3(gold, plan, rows, bootstrap_draws=5)
    first = report["per_run"]["A/first_pass/1"]
    assert first["contract_invalid_count"] == 2
    assert first["summary"]["A"] == 2
