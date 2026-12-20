import json
from collections import Counter

import pytest

from scripts import tv4_blind as runner
from scripts.tv4_compare import compare
from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase3 import evaluate_phase3


def questions():
    return [dict(question_id=f"Q{i}", question=f"Câu {i}", question_date="2026-12-18") for i in range(36)]


def test_schedule_and_no_gold():
    qs = questions()
    jobs = runner.schedule(qs)
    assert len({j["job_id"] for j in jobs}) == 468
    assert Counter(j["method"] for j in jobs) == {"B0": 36, "C2.1": 216, "C2.2": 216}
    assert Counter(j["max_llm_calls"] for j in jobs) == {0: 36, 1: 216, 3: 216}
    for bad in (qs[:-1], [qs[1], *qs[1:]], [dict(qs[0], gold={}), *qs[1:]]):
        with pytest.raises(ValueError):
            runner.schedule(bad)


def test_closed_by_default():
    lock = dict(stage="approved", hashes={"code": "demo"}, tv5_reviewed=True,
                snapshot_confirmed=True, dev_passed=True, gold_sha256="a"*64,
                scorer_sha256="b"*64, decision_sha256="c"*64)
    runner.check_lock(lock, lock["hashes"])
    for key in ("tv5_reviewed", "dev_passed", "snapshot_confirmed", "gold_sha256", "stage"):
        with pytest.raises(ValueError):
            runner.check_lock(dict(lock, **{key: None}), lock["hashes"])
    with pytest.raises(ValueError):
        runner.check_lock(lock, {"code": "changed"})


def test_offline_session_and_handoff(tmp_path):
    folder = tmp_path / "synthetic"
    result = runner.smoke(folder)
    assert result["counts"] == {"execution_error": 144, "collected": 324}
    assert runner.verify(folder) == result
    with pytest.raises(FileExistsError):
        runner.smoke(folder)
    plan = runner.read(folder / "plan.json")
    rows = [json.loads(line) for line in (folder / "collected.jsonl").read_bytes().splitlines()]
    cases = [GoldCase(question_id=f"SYN{i:02}", status="ok", answer_type="single",
                      metric="net_revenue", ticker="AAA", period="2024Q3", value=1500,
                      unit="VND", family=str(i % 9)) for i in range(36)]
    report = evaluate_phase3(cases, plan, rows, bootstrap_draws=5)
    assert len(report["per_run"]) == 13
    assert all(r["contract_invalid_count"] == 0 and r["summary"]["N"] == 36
               for r in report["per_run"].values())
    decisions = tmp_path / "decisions.jsonl"
    fixture = [dict(job_id=r["job_id"], question_id=r["question_id"], silent_wrong=False,
                    answered=False, wrong_answer=False,
                    behavior_correct=r["method"] == "C2.2" and r["seed"] != 33) for r in rows]
    decisions.write_bytes(b"".join(map(runner.encode, reversed(fixture))))
    counts = compare(folder, decisions, tmp_path / "results")
    assert counts["repair/11"]["improved"] == 36
    assert counts["first_pass/33"]["both_wrong"] == 36
    decisions.write_bytes(runner.encode(fixture[0]))
    with pytest.raises(ValueError):
        compare(folder, decisions, tmp_path / "missing")
    row = rows[1]
    with pytest.raises(ValueError, match="budget"):
        runner.collect(plan["jobs"][1], dict(row, execution_meta={"num_llm_calls": 4}))
    with (folder / "raw.jsonl").open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(ValueError, match="Hash mismatch"):
        runner.verify(folder)
