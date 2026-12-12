from __future__ import annotations

import hashlib
import json
from zipfile import ZipFile

import pytest

from scripts import prepare_phase3_scorer_gold, score_phase3


def _write_json(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_private_gold_conversion_and_scoring_custody(tmp_path, monkeypatch):
    monkeypatch.setattr(prepare_phase3_scorer_gold, "RUNS", tmp_path.resolve())
    monkeypatch.setattr(score_phase3, "RUNS", tmp_path.resolve())
    questions = [{"id": "SYN_1", "family_id": "synthetic_family", "tickers": ["SYN"],
                  "period": "FY2024"}]
    raw_gold = [{"question_id": "SYN_1", "status": "ok", "value": 5, "unit": "VND"}]
    members = {
        "keeper/questions.json": json.dumps(questions).encode(),
        "keeper/gold.json": json.dumps(raw_gold).encode(),
        "runner/questions.for-runner.json": b"[]",
        "manifest.json": b"{}",
    }
    handoff = tmp_path / "handoff.zip"
    with ZipFile(handoff, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    seal = tmp_path / "seal.json"
    _write_json(seal, {"handoff_sha256": _sha(handoff.read_bytes()), "test_count": 1,
                       "sealed_members_sha256": {name: _sha(data) for name, data in members.items()
                                                 if name != "manifest.json"}})
    mapping = tmp_path / "mapping.json"
    _write_json(mapping, {"reviewed_by": "fixture-reviewer",
                          "metric_by_family": {"synthetic_family": "synthetic_metric"}})
    scorer_gold = tmp_path / "scorer-gold.json"
    prepare_phase3_scorer_gold.prepare(handoff, seal, mapping, scorer_gold)
    assert json.loads(scorer_gold.read_text())[0]["value"] == 5
    job = {"job_id": "A.first_pass.1.SYN_1", "method": "A", "mode": "first_pass",
           "run": 1, "seed": 11, "question_id": "SYN_1"}
    session = tmp_path / "session"
    session.mkdir()
    plan = {"gold_sha256": _sha(members["keeper/gold.json"]), "jobs": [job]}
    _write_json(session / "plan.json", plan)
    collected = {**job, "collection_status": "collected", "output": {
        "contract_version": "0.1", "pipeline": "A",
        "question_id": "SYN_1", "status": "ok", "answer_type": "single",
        "metric": "synthetic_metric", "ticker": "SYN", "period": "FY2024",
        "value": 5, "unit": "VND", "warnings": [],
    }}
    (session / "collected.jsonl").write_text(json.dumps(collected) + "\n", encoding="utf-8")
    _write_json(session / "custody.json", {"plan_sha256": score_phase3.digest(session / "plan.json")})
    _write_json(session / "collection.json", {"collected_sha256": score_phase3.digest(session / "collected.jsonl")})
    report_path = score_phase3.score_session(session, handoff, seal, scorer_gold, mapping, draws=5)
    report = json.loads(report_path.read_text())
    assert report["per_run"]["A/first_pass/1"]["summary"]["N"] == 1
    assert report["per_run"]["A/first_pass/1"]["summary"]["A"] == 1
    with pytest.raises(ValueError, match="new file"):
        score_phase3.score_session(session, handoff, seal, scorer_gold, mapping, draws=5)
    (session / "collected.jsonl").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="collected log hash"):
        score_phase3.score_session(session, handoff, seal, scorer_gold, mapping,
                                   output=session / "second-report.json", draws=5)
