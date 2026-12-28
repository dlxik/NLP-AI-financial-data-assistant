import json
from collections import Counter

import pytest

from scripts import tv4_blind as runner
from scripts.tv4_compare import compare
from fin_assistant.evaluation.models import GoldCase
from fin_assistant.evaluation.phase4_policy import evaluate_phase4
from scripts.tv4_score_view import score_view, export_view


def questions():
    return [dict(question_id=f"Q{i}", question=f"Câu {i}", question_date="2026-12-18") for i in range(36)]


def test_schedule_and_no_gold():
    qs = questions()
    jobs = runner.schedule(qs)
    assert len({j["job_id"] for j in jobs}) == 252
    assert Counter(j["method"] for j in jobs) == {"B0": 36, "C2.1": 108, "C2.2": 108}
    assert Counter(j["max_llm_calls"] for j in jobs) == {0: 36, 3: 216}
    for bad in (qs[:-1], [qs[1], *qs[1:]], [dict(qs[0], gold={}), *qs[1:]]):
        with pytest.raises(ValueError):
            runner.schedule(bad)


def test_closed_by_default():
    lock = dict(stage="approved", hashes={"code": "demo"}, tv5_reviewed=True,
                snapshot_confirmed=True, dev_passed=True, gold_sha256="a"*64,
                scorer_sha256=runner.scorer_hash(), decision_sha256="c"*64)
    runner.check_lock(lock, lock["hashes"])
    for key in ("tv5_reviewed", "dev_passed", "snapshot_confirmed", "gold_sha256", "stage"):
        with pytest.raises(ValueError):
            runner.check_lock(dict(lock, **{key: None}), lock["hashes"])
    with pytest.raises(ValueError):
        runner.check_lock(lock, {"code": "changed"})


def test_offline_session_and_handoff(tmp_path):
    folder = tmp_path / "synthetic"
    result = runner.smoke(folder)
    assert result["counts"] == {"execution_error": 72, "collected": 180}
    assert runner.verify(folder) == result
    with pytest.raises(FileExistsError):
        runner.smoke(folder)
    assert export_view(folder, tmp_path / "score") == 468
    plan, rows = score_view(folder)
    assert plan["physical_jobs"] == 252 and plan["derived_jobs"] == 216
    assert sum(bool(r.get("derived_from")) for r in rows) == 216
    assert all(not r["execution_meta"] for r in rows if r.get("derived_from"))
    cases = [GoldCase(question_id=f"SYN{i:02}", status="ok", answer_type="single",
                      metric="net_revenue", ticker="AAA", period="2024Q3", value=1500,
                      unit="VND", family=str(i % 9)) for i in range(36)]
    report = evaluate_phase4(cases, plan, rows, bootstrap_draws=5)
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
    assert len(runner.read(tmp_path / "results/first-error-review.json")) == 180
    from scripts.score_phase4 import blind_protocol, derive_first_pass
    original, collected, _ = blind_protocol(folder)
    tv5_plan, tv5_rows, n = derive_first_pass(original, collected)
    assert n == 216
    scored = []
    evaluate_phase4(cases, tv5_plan, tv5_rows, bootstrap_draws=5, decision_rows=scored)
    derived = tmp_path / "derived-first-pass-decisions.jsonl"
    ids = {j["job_id"] for j in original["jobs"]}
    decisions.write_bytes(b"".join(runner.encode(d) for d in scored if d["job_id"] in ids))
    derived.write_bytes(b"".join(runner.encode(d) for d in scored if d["job_id"] not in ids))
    compare(folder, decisions, tmp_path / "tv5-results", derived)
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


def test_live_session_uses_frozen_b0_rows(tmp_path, monkeypatch):
    execute = runner.execute
    with pytest.raises(ValueError, match="frozen B0"):
        execute(tmp_path / "missing", questions(), None, None, None, "live", {})

    def with_rows(folder, qs, store, cfg, client, kind, hashes):
        b0 = runner.B0System(store, policy="default")
        rows = []
        for q in qs:
            out = runner.answer_contract(b0, q["question"], question_id=q["question_id"],
                                         question_date=q["question_date"]).to_dict()
            rows.append(dict(question_id=q["question_id"], output=out, latency_ms=123.0))
        monkeypatch.setattr(runner, "B0System", None)  # Phiên không được dựng B0 từ src/.
        return execute(folder, qs, store, cfg, client, kind, hashes, b0_rows=rows)

    monkeypatch.setattr(runner, "execute", with_rows)
    result = runner.smoke(tmp_path / "frozen")
    assert result["counts"] == {"execution_error": 72, "collected": 180}
    _, rows = score_view(tmp_path / "frozen")
    assert [r["execution_meta"]["latency_ms"] for r in rows if r["method"] == "B0"] == [123.0] * 36


def test_timeout_and_successful_repair(tmp_path, monkeypatch):
    original = runner.MockLLMClient.generate
    calls = 0

    def simulated(self, system_prompt, user_prompt, config):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("LLM API call failed after retries: timed out")
        if calls in (2, 4):
            from fin_assistant.pipelines.llm_client import LLMResponse
            return LLMResponse("invalid", "fixture")
        if calls == 5:
            raise TimeoutError()
        return original(self, system_prompt, user_prompt, config)

    monkeypatch.setattr(runner.MockLLMClient, "generate", simulated)
    folder = tmp_path / "timeouts"
    runner.smoke(folder)
    plan, rows = score_view(folder)
    assert len(rows) == 468
    assert rows[1]["error_type"] == rows[2]["error_type"] == "timeout"
    assert rows[3]["collection_status"] == "collected"
    assert rows[4]["error_type"] == "first_pass_rejected" and rows[4]["output"] is None
    assert rows[5]["error_type"] == "timeout" and rows[5]["execution_meta"]["num_llm_calls"] == 2
    assert rows[6]["error_type"] == "first_pass_rejected"
    assert rows[7]["collection_status"] == "collected"
