"""Luồng đầy đủ trên dữ liệu thật: ô nguồn TV1 → FactStore → B0 → Output Contract → bộ chấm TV5.

Chỉ dùng 30 câu ``pilot_public``. Gold chỉ được đọc để chấm, sau khi đã có dự đoán.
"""

from __future__ import annotations

import pytest

from fin_assistant.b0.pilot import load_questions, run_pilot
from fin_assistant.etl.pilot_snapshot import ROOT, build_pilot_store
from fin_assistant.evaluation import score_batch
from fin_assistant.evaluation.io import load_gold
from fin_assistant.semantic import Status, get_metric

GOLD = ROOT / "benchmark/phase1/evaluation/gold.json"

# Ca B0 chưa đạt trên pilot (ghi nhận, không che): P20/P21 câu mơ hồ kỳ/đo lường B0 tự giả định;
# P22 Gold đòi hỏi lại; P23 chênh lệch tuyệt đối B0 chưa hỗ trợ (từ chối có lý do).
KNOWN_GAPS = {"P20", "P21", "P22", "P23"}


@pytest.fixture(scope="module")
def results():
    return run_pilot(load_questions())


@pytest.fixture(scope="module")
def report(results):
    return score_batch(load_gold(GOLD), [o.to_dict() for o, _ in results])


def test_all_pilot_outputs_satisfy_output_contract(results):
    assert len(results) == 30
    assert {o.question_id: errs for o, errs in results if errs} == {}


def test_pilot_score_and_known_gaps(report):
    failed = {c.question_id for c in report.cases if not c.behavior_correct}
    assert failed == KNOWN_GAPS
    assert report.n == 30 and report.behavior_correct_count == 26
    # Lỗi âm thầm chỉ còn ở 2 câu mơ hồ mà B0 trả lời bằng giả định công khai.
    assert {c.question_id for c in report.cases if c.silent_wrong} == {"P20", "P21"}


def test_roe_total_convention_end_to_end(report):
    ok = {c.question_id for c in report.cases if c.behavior_correct}
    assert {"P13", "P14", "P15", "P16", "P17", "P28", "P29"} <= ok


def test_full_year_growth_is_not_quarter_growth(results):
    by_id = {o.question_id: o for o, _ in results}
    for qid in ("P10", "P11", "P12"):
        assert by_id[qid].period == "FY2024" and by_id[qid].interpreted_query.transform == "ytd_yoy"


def test_withheld_fixture_reports_missing_opening_equity(results):
    p28 = next(o for o, _ in results if o.question_id == "P28")
    assert p28.details["fixture_id"] == "withhold_mwg_opening_equity"
    assert p28.status.value == "missing_data" and p28.value is None
    warning = next(w for w in p28.warnings if w.code.value == "missing_input")
    assert (warning.ticker, warning.period, warning.item_code) == ("MWG", "2023-12-31", "BS.EQUITY_TOTAL")


def test_every_answer_traces_to_pdf_page(results):
    for out, _ in results:
        if out.status.value == "ok":
            refs = [i.source_ref for i in out.inputs] + [i.source_ref for r in out.rows for i in r.inputs]
            assert refs and all(".pdf#page=" in ref for ref in refs), out.question_id


def test_fixture_store_hides_only_withheld_cell():
    full, held = build_pilot_store(), build_pilot_store("withhold_mwg_opening_equity")
    assert get_metric(full, "roe_total", "MWG", "2024Q4", as_of="2026-11-22").status is Status.OK
    assert get_metric(held, "roe_total", "MWG", "2024Q4", as_of="2026-11-22").status is Status.MISSING_DATA
    assert get_metric(held, "roe_total", "HPG", "2024Q4", as_of="2026-11-22").status is Status.OK


def test_unknown_fixture_is_rejected():
    with pytest.raises(KeyError):
        build_pilot_store("no_such_fixture")
