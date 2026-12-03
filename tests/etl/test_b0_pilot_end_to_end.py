"""Luồng đầy đủ trên dữ liệu thật: ô nguồn TV1 → FactStore → B0 → Output Contract → bộ chấm TV5.

Chỉ dùng 30 câu ``pilot_public``. Gold chỉ được đọc để chấm, sau khi đã có dự đoán.
"""

from __future__ import annotations

import pytest
import pandas as pd

from fin_assistant.b0.pilot import load_questions, run_pilot
from fin_assistant.etl.pilot_snapshot import ROOT, build_pilot_store
from fin_assistant.evaluation import score_batch
from fin_assistant.evaluation.io import load_gold
from fin_assistant.semantic import Status, get_metric

GOLD = ROOT / "benchmark/phase1/evaluation/gold.json"

@pytest.fixture(scope="module")
def results():
    return run_pilot(load_questions())


@pytest.fixture(scope="module")
def report(results):
    return score_batch(load_gold(GOLD), [o.to_dict() for o, _ in results])


def test_all_pilot_outputs_satisfy_output_contract(results):
    assert len(results) == 30
    assert {o.question_id: errs for o, errs in results if errs} == {}


def test_pilot_score(report):
    assert report.n == report.behavior_correct_count == 30
    assert not any(case.silent_wrong for case in report.cases)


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


def test_external_snapshot_supplies_values_and_respects_withheld_fixture(tmp_path):
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cell = ((facts.ticker == "HPG") & (facts.item_code == "net_revenue")
            & (facts.fiscal_year == 2024) & (facts.period_type == "Q"))
    facts.loc[cell, "value"] = 987654321
    path = tmp_path / "facts.csv"
    facts.to_csv(path, index=False)
    questions = [q for q in load_questions() if q["id"] in ("P01", "P28")]
    (answer, first_errors), (withheld, other_errors) = run_pilot(questions, facts_path=path)
    assert not first_errors and not other_errors
    assert answer.value == 987654321
    assert len(answer.details["snapshot_sha256"]) == 64
    assert withheld.status.value == "missing_data" and withheld.value is None
    assert any(w.item_code == "BS.EQUITY_TOTAL" for w in withheld.warnings)
