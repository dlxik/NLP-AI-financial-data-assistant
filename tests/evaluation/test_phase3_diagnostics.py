from __future__ import annotations

import hashlib
import json

import pytest

from scripts import score_phase3_diagnostics
from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase3_diagnostics import classify_diagnostics


HASH = "a" * 64


def _output(qid: str, value: float, pipeline: str) -> dict:
    return {"contract_version": "0.1", "pipeline": pipeline, "question_id": qid,
            "status": "ok", "answer_type": "single", "metric": "synthetic_metric",
            "ticker": "SYN", "period": "2024Q1", "value": value, "unit": "VND", "warnings": []}


def _fixtures():
    gold = [GoldCase.from_dict({"question_id": f"SYN_{i}", "status": "ok", "answer_type": "single",
                                "metric": "synthetic_metric", "ticker": "SYN", "period": "2024Q1",
                                "value": float(i), "unit": "VND", "family": "synthetic_family"})
            for i in range(4)]
    jobs = [{"job_id": f"A.first_pass.1.SYN_{i}", "method": "A", "mode": "first_pass",
             "run": 1, "seed": 11, "question_id": f"SYN_{i}"} for i in range(4)]
    collected = [{**job, "collection_status": "collected",
                  "output": _output(job["question_id"], 99, "A")} for job in jobs]
    register = [{"id": f"DX_{i}", "origin_job_id": job["job_id"],
                 "origin_log_sha256": HASH, "status": "reviewed", "annotated_by": "TV4",
                 "reviewed_by": "TV5", "canonical_query": {"metric": "synthetic_metric"},
                 "gold_query": {"op": "constant", "value": float(i)},
                 "source_cell_ids": ["SYN_cell"], "expected_result": float(i)}
                for i, job in enumerate(jobs)]
    register[3]["status"] = "pending_annotation"
    records = [{"id": f"DX_{i}", "conversion": {"status": "ok"},
                "tree_on_data": {"status": "ok", "value": float(i if i < 2 else 77)}}
               for i in range(3)]
    predictions = [_output("DX_0", 0, "C-diag"), _output("DX_1", 99, "C-diag"),
                   _output("DX_2", 99, "C-diag")]
    return gold, {"jobs": jobs}, collected, register, records, predictions


def test_diagnostics_separate_understanding_formula_and_data_with_reviewed_cases():
    args = _fixtures()
    report = classify_diagnostics(*args, origin_log_sha256=HASH)
    assert report["case_count"] == 4 and report["reviewed_count"] == 3
    assert report["categories"] == {"data_or_gold_mismatch": 1, "formula_or_executor": 1,
                                    "question_understanding_or_generation": 1, "unreviewed": 1}
    assert report["by_method"]["A"] == report["categories"]
    assert len(report["cases"]) == 4


def test_diagnostics_reject_wrong_origin_hash_or_nonindependent_review():
    args = list(_fixtures())
    args[3][0]["origin_log_sha256"] = "b" * 64
    with pytest.raises(ValueError, match="provenance mismatch"):
        classify_diagnostics(*args, origin_log_sha256=HASH)
    args = list(_fixtures())
    args[3][0]["reviewed_by"] = "TV4"
    with pytest.raises(ValueError, match="independent review"):
        classify_diagnostics(*args, origin_log_sha256=HASH)
    args = list(_fixtures())
    args[3][0].pop("gold_query")
    with pytest.raises(ValueError, match="incomplete"):
        classify_diagnostics(*args, origin_log_sha256=HASH)
    args = list(_fixtures())
    args[2][0]["seed"] = 999
    with pytest.raises(ValueError, match="identity changed"):
        classify_diagnostics(*args, origin_log_sha256=HASH)


def test_diagnostics_do_not_call_a_successful_original_run_an_error():
    args = list(_fixtures())
    args[2][0]["output"]["value"] = 0
    report = classify_diagnostics(*args, origin_log_sha256=HASH)
    assert report["cases"][0]["category"] == "not_original_error"


def test_clarify_failure_is_not_classified_as_numeric_or_data_error():
    args = list(_fixtures())
    args[0][0] = GoldCase.from_dict({
        "question_id": "SYN_0", "status": "needs_clarification", "answer_type": "action",
        "metric": None, "ticker": "SYN", "period": "FY2024", "value": None,
        "unit": None, "family": "synthetic_family",
        "required_candidates": ["roe_ttm", "roe_total"],
    })
    args[3][0]["gold_query"] = {"kind": "clarify", "metric": "roe_ttm",
                                "ticker": "SYN", "candidates": ["roe_ttm", "roe_total"]}
    args[4][0]["tree_on_data"] = {"status": "missing"}
    report = classify_diagnostics(*args, origin_log_sha256=HASH)
    assert report["cases"][0]["category"] == "action_output_mismatch"


def test_diagnostic_cli_checks_official_score_custody_and_writes_private_report(tmp_path, monkeypatch):
    monkeypatch.setattr(score_phase3_diagnostics, "RUNS", tmp_path.resolve())
    gold, plan, collected, register, records, predictions = _fixtures()
    session = tmp_path / "session"
    diag_dir = tmp_path / "diagnostic"
    session.mkdir()
    diag_dir.mkdir()

    def write_json(path, value):
        path.write_text(json.dumps(value) + "\n", encoding="utf-8")

    def write_jsonl(path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    write_json(session / "plan.json", plan)
    write_jsonl(session / "collected.jsonl", collected)
    write_json(session / "custody.json", {"plan_sha256": sha(session / "plan.json")})
    write_json(session / "collection.json", {"collected_sha256": sha(session / "collected.jsonl")})
    for case in register:
        case["origin_log_sha256"] = sha(session / "collected.jsonl")
    write_json(diag_dir / "register.json", register)
    write_jsonl(diag_dir / "records.jsonl", records)
    write_jsonl(diag_dir / "predictions.jsonl", predictions)
    scorer_gold = tmp_path / "scorer-gold.json"
    write_json(scorer_gold, [
        {"question_id": g.question_id, "status": g.status, "answer_type": g.answer_type,
         "metric": g.metric, "ticker": g.ticker, "period": g.period,
         "value": g.value, "unit": g.unit, "family": g.family} for g in gold
    ])
    official = tmp_path / "tv5-score.json"
    write_json(official, {"input_sha256": {
        "plan": sha(session / "plan.json"), "collected": sha(session / "collected.jsonl"),
        "scorer_gold": sha(scorer_gold)}})
    output = tmp_path / "tv5-error-matrix.json"
    score_phase3_diagnostics.score_diagnostic_run(
        session, official, scorer_gold, diag_dir / "register.json", diag_dir, output)
    assert json.loads(output.read_text(encoding="utf-8"))["categories"]["formula_or_executor"] == 1
    with pytest.raises(ValueError, match="new file"):
        score_phase3_diagnostics.score_diagnostic_run(
            session, official, scorer_gold, diag_dir / "register.json", diag_dir, output)
