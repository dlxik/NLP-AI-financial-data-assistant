"""Synthetic Phase 4 log scoring; no sealed questions or Gold."""

import json
import hashlib

from scripts import score_phase4


def _write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")


def _lines(path, values):
    path.write_text("".join(json.dumps(value) + "\n" for value in values), encoding="utf-8")


def test_dev_logs_score_and_derive_first_pass_without_rerunning_model(tmp_path, monkeypatch):
    monkeypatch.setattr(score_phase4, "RUNS", tmp_path.resolve())
    gold = tmp_path / "gold.json"
    _write(gold, [
        {"question_id": qid, "family": family, "status": "ok", "answer_type": "single",
         "metric": None, "ticker": "SYN", "period": "FY2024", "value": value,
         "unit": "times", "abs_tol": 1e-8, "rel_tol": 0}
        for qid, family, value in (("Q1", "f1", 2.0), ("Q2", "f2", 3.0))
    ])
    dev = tmp_path / "dev"
    dev.mkdir()
    _write(dev / "eval_summary.json", {"question_count": 2, "runs": [
        {"method": method, "mode": "repair", "seed": 11} for method in ("C2.1", "C2.2")
    ]})
    for method in ("C2.1", "C2.2"):
        tag = method.lower().replace(".", "_") + "_repair_s11"
        _lines(dev / f"predictions_{tag}.jsonl", [
            {"question_id": qid, "contract_version": "0.1", "pipeline": method,
             "status": "ok", "answer_type": "single", "metric": "synthetic_metric",
             "ticker": "SYN", "period": "FY2024", "value": value,
             "unit": "times", "warnings": []}
            for qid, value in (("Q1", 2.0), ("Q2", 3.0))
        ])
        _lines(dev / f"per_step_traces_{tag}.jsonl", [
            {"question_id": "Q1", "num_llm_calls": 1, "latency_ms": 10},
            {"question_id": "Q2", "num_llm_calls": 2, "latency_ms": 20},
        ])
    result = score_phase4.score(session=None, dev_run=dev, gold=gold, dev_zip=None,
                                dev38_source=None, output=tmp_path / "scored", draws=10)
    aggregate = json.loads((result / "aggregate.json").read_text(encoding="utf-8"))
    decisions = score_phase4.read_jsonl(result / "decisions.jsonl")
    derived = score_phase4.read_jsonl(result / "derived-first-pass-decisions.jsonl")
    assert aggregate["derived_first_pass_jobs"] == 4
    assert aggregate["per_run"]["C2.2/repair/1"]["numeric_value_correct"] == 2
    assert aggregate["per_run"]["C2.2/first_pass/1"]["numeric_value_correct"] == 1
    assert len(decisions) == len(derived) == 4
    assert aggregate["phase4_bootstrap"]["c22_minus_c21"]["repair"]["numeric_ci95"] == [0.0, 0.0]


def test_blind_session_requires_approved_gold_hash_and_checks_custody(tmp_path, monkeypatch):
    monkeypatch.setattr(score_phase4, "RUNS", tmp_path.resolve())
    gold = tmp_path / "gold.json"
    _write(gold, [{"question_id": "Q1", "family": "f1", "status": "ok",
                   "answer_type": "single", "metric": None, "ticker": "SYN",
                   "period": "FY2024", "value": 2.0, "unit": "times"}])
    session = tmp_path / "session"
    session.mkdir()
    job = {"job_id": "C2.2.repair.11.Q1", "question_id": "Q1", "method": "C2.2",
           "mode": "repair", "run": 1, "seed": 11}
    plan = {"jobs": [job]}
    _write(session / "plan.json", plan)
    _lines(session / "collected.jsonl", [{**job, "collection_status": "collected",
        "execution_meta": {"num_llm_calls": 1, "latency_ms": 10},
        "output": {"question_id": "Q1", "contract_version": "0.1", "pipeline": "C2.2",
                   "status": "ok", "answer_type": "single", "metric": "synthetic_metric",
                   "ticker": "SYN", "period": "FY2024", "value": 2.0,
                   "unit": "times", "warnings": []}}])
    encoded = (json.dumps([job], sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()
    _write(session / "custody.json", {"hashes": {"schedule": hashlib.sha256(encoded).hexdigest()}})
    _write(session / "collection.json", {"sha256": {
        name: score_phase4.digest(session / name) for name in ("plan.json", "collected.jsonl")}})
    import pytest
    with pytest.raises(ValueError, match="requires --expected-gold-sha256"):
        score_phase4.score(session=session, dev_run=None, gold=gold, dev_zip=None,
                           dev38_source=None, output=tmp_path / "unapproved", draws=5)
    result = score_phase4.score(session=session, dev_run=None, gold=gold, dev_zip=None,
                                dev38_source=None, output=tmp_path / "approved",
                                expected_gold_sha256=score_phase4.digest(gold), draws=5)
    assert len(score_phase4.read_jsonl(result / "decisions.jsonl")) == 1
    assert len(score_phase4.read_jsonl(result / "derived-first-pass-decisions.jsonl")) == 1
    assert json.loads((result / "aggregate.json").read_text())["scorer_manifest_sha256"]
