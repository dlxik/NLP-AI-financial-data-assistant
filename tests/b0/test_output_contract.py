"""B0 → PipelineOutput: mọi dạng câu trả lời phải hợp lệ theo Output Contract v0.1 (TV3)."""

import json

import pytest

from fin_assistant.b0 import answer_contract
from fin_assistant.pipelines.contract import PipelineOutput, validate_output_contract

QDATE = "2025-02-15"


def run(b0, question, qid="T1"):
    out = answer_contract(b0, question, question_id=qid, question_date=QDATE)
    assert validate_output_contract(out) == [], (question, validate_output_contract(out))
    # vòng JSON: TV5 đọc đúng dạng đã ghi
    payload = json.loads(json.dumps(out.to_dict(), ensure_ascii=False))
    assert PipelineOutput.from_dict(payload).to_dict() == payload
    return payload


@pytest.mark.parametrize("question", [
    "Doanh thu thuần quý 3/2024 của AAA",
    "Doanh thu thuần quý 3/2024 của AAA tăng bao nhiêu so với cùng kỳ?",
    "Doanh thu thuần 9 tháng 2024 của AAA",
    "ROE của AAA quý 3/2024",
    "ROE của DDD quý 3/2024",
    "Doanh thu thuần của NHA quý 3/2024",
    "Biên lợi nhuận của AAA quý 3/2024",
    "EPS của AAA quý 3/2024",
    "Doanh thu thuần quý 4/2024 của NHA",
    "Doanh thu thuần quý 3/2024 của AAA, BBB và CCC",
    "Công ty nào có doanh thu quý 3/2024 trên 100000 tỷ?",
    "Top 2 công ty có ROE cao nhất quý 3/2024",
    "Công ty nào có ROE cao nhất quý 3/2024?",
    "Vốn chủ sở hữu của AAA quý 3/2024",
])
def test_every_answer_shape_is_contract_valid(b0, question):
    run(b0, question)


def test_single_answer_uses_contract_labels(b0):
    d = run(b0, "Doanh thu thuần 9 tháng 2024 của AAA tăng trưởng bao nhiêu so với cùng kỳ?", "Q1")
    assert (d["question_id"], d["pipeline"], d["status"], d["answer_type"]) == ("Q1", "B0", "ok", "single")
    assert (d["metric"], d["ticker"], d["period"], d["unit"]) == ("net_revenue_yoy", "AAA", "9M2024", "ratio")
    assert d["interpreted_query"]["transform"] == "ytd_yoy"
    assert d["execution_meta"]["num_llm_calls"] == 0
    assert d["details"]["internal_metric"] == "net_revenue_ytd_yoy"


def test_stock_answer_and_inputs_use_dates(b0):
    d = run(b0, "Vốn chủ sở hữu của AAA quý 3/2024")
    assert d["period"] == "2024-09-30"
    assert {i["period"] for i in d["inputs"]} <= {"2024-09-30"}


def test_table_and_empty_filter(b0):
    table = run(b0, "Doanh thu thuần quý 3/2024 của AAA, CCC và EEE")
    assert table["answer_type"] == "table" and table["status"] == "ok"
    assert {r["ticker"] for r in table["rows"]} == {"AAA", "CCC", "EEE"}
    assert all(r["metric"] == "net_revenue" and r["period"] == "2024Q3" for r in table["rows"])
    empty = run(b0, "Trong AAA, CCC và EEE, công ty nào có doanh thu thuần quý 3/2024 trên 100000 tỷ?")
    assert (empty["status"], empty["answer_type"], empty["rows"]) == ("empty_valid", "table", [])


def test_rank_top1_is_single_answer_and_keeps_ranking(b0):
    d = run(b0, "Trong AAA và CCC, công ty nào có doanh thu thuần quý 3/2024 cao nhất?")
    assert (d["answer_type"], d["ticker"], d["period"]) == ("single", "AAA", "2024Q3")
    assert [r["ticker"] for r in d["details"]["rank"]["ranked"]][0] == "AAA"
    top2 = run(b0, "Top 2 công ty có ROE cao nhất quý 3/2024")
    assert top2["answer_type"] == "table" and len(top2["rows"]) == 2


def test_non_answers_are_actions_with_reason(b0):
    bank = run(b0, "Doanh thu thuần của NHA quý 3/2024")
    assert (bank["status"], bank["answer_type"], bank["value"]) == ("needs_clarification", "action", None)
    assert {"net_interest_income", "total_operating_income"} <= set(bank["candidates"])
    assert any(w["code"] == "bank_no_net_revenue" and w["ticker"] == "NHA" for w in bank["warnings"])
    neg = run(b0, "ROE của DDD quý 3/2024")
    assert neg["status"] == "not_meaningful" and neg["answer_type"] == "action"
    assert any(w["code"] == "negative_equity" for w in neg["warnings"])
    refused = run(b0, "EPS của AAA quý 3/2024")
    assert refused["status"] == "not_applicable" and refused["metric"] == "unresolved" and refused["message"]


def test_b0_internal_warning_codes_never_reach_the_contract(b0):
    allowed = {"missing_input", "not_yet_published", "out_of_scope_ticker", "negative_equity",
               "non_positive_base", "denominator_near_zero", "extreme_value", "fallback_ending_equity",
               "bank_no_net_revenue", "metric_not_applicable", "restated_value", "derived_value",
               "newer_period_available", "mixed_periods", "partial_coverage", "excluded_not_meaningful"}
    for question in ("ROE các ngân hàng quý 3/2024", "Doanh thu thuần quý 3/2023 của EEE",
                     "Lợi nhuận của AAA quý 3/2024", "Doanh thu của XYZ quý 3/2024"):
        d = run(b0, question)
        codes = {w["code"] for w in d["warnings"]}
        codes |= {w["code"] for r in (*d["rows"], *d["excluded"]) for w in r["warnings"]}
        assert codes <= allowed, (question, codes)
