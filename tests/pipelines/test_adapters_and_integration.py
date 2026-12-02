"""Kiểm thử adapter TV2/TV4 → Output Contract v0.1 và luồng tích hợp 30 câu pilot với TV5."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_snapshot import ROOT, build_pilot_fact_dataframe, load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import score_batch
from fin_assistant.evaluation.io import load_gold
from fin_assistant.pipelines import (
    AnswerType,
    Status,
    WarnCode,
    b0_answer_to_pipeline_output,
    make_invalid_prediction_record,
    normalize_period_label,
    normalize_tv4_unit,
    normalize_tv4_warn_code,
    validate_output_contract,
)


def test_normalize_period_unit_and_warncode_helpers() -> None:
    assert normalize_period_label("Q4/2024") == "2024Q4"
    assert normalize_period_label("Q4/2024", metric="net_revenue_ytd", transform="ytd") == "FY2024"
    assert normalize_period_label("Q3/2024", metric="net_revenue_ytd", transform="ytd") == "9M2024"
    assert normalize_period_label("Q4/2024", metric="roe_total") == "TTM@2024-12-31"

    assert normalize_tv4_unit(14.5, "pct") == (0.145, "ratio")
    assert normalize_tv4_unit(1000.0, "VND") == (1000.0, "VND")
    assert normalize_tv4_warn_code("BANK_REVENUE_UNDEFINED") == WarnCode.BANK_NO_NET_REVENUE.value
    assert normalize_tv4_warn_code("MISSING_OPENING_EQUITY") == WarnCode.MISSING_INPUT.value


def test_make_invalid_prediction_record_counts_in_tv5_scorer() -> None:
    gold = load_gold(ROOT / "benchmark/phase1/evaluation/gold.json")[:1]
    bad = make_invalid_prediction_record(
        question_id=gold[0].question_id,
        pipeline="pilot_llm",
        error_type="json_parse_error",
        error_message="Unexpected token",
    )
    summary = score_batch(gold, [bad]).to_dict()
    assert summary["N"] == 1
    assert summary["A"] == 0
    assert summary["behavior_accuracy"] == 0.0


def test_b0_adapter_validates_all_30_pilot_questions_and_scores_with_tv5() -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    store = build_fact_store(facts, vn30, keep_only=True, tickers=["FPT", "HPG", "MWG", "TCB", "VCB"])
    b0 = B0System(store, policy="default")

    questions = json.loads(
        (ROOT / "benchmark/phase1/pilot_questions.json").read_text(encoding="utf-8")
    )
    gold = load_gold(ROOT / "benchmark/phase1/evaluation/gold.json")

    outputs = []
    for q in questions:
        ans = b0.answer(q["question"], question_date=q.get("question_date"))
        out = b0_answer_to_pipeline_output(ans, question_id=str(q["id"]))
        assert validate_output_contract(out) == [], f"{q['id']} failed contract"
        outputs.append(out)

    # P07: FY2024 được chuẩn hóa từ net_revenue_ytd @ Q4/2024
    p07 = next(o for o in outputs if o.question_id == "P07")
    assert p07.status is Status.OK
    assert p07.metric == "net_revenue"
    assert p07.period == "FY2024"

    # P18: ứng viên ngân hàng được ánh xạ sang token của TV4/TV5 và cảnh báo khớp kỳ FY2024
    p18 = next(o for o in outputs if o.question_id == "P18")
    assert p18.status is Status.NEEDS_CLARIFICATION
    assert {"net_interest_income", "total_operating_income"}.issubset(set(p18.candidates))
    assert p18.warnings[0].period == "FY2024"

    # P25: rank 1 mã được rút gọn thành single
    p25 = next(o for o in outputs if o.question_id == "P25")
    assert p25.answer_type is AnswerType.SINGLE
    assert p25.ticker == "MWG"

    # Chấm toàn bộ 30 câu qua Bộ chấm TV5 (B0 trả kết quả thực tế, không ép đạt 100%)
    report = score_batch(gold, [o.to_dict() for o in outputs]).to_dict()
    assert report["N"] == 30
    assert report["A"] > 0
    assert report["behavior_correct_count"] >= 15
    assert report["extra_prediction_ids"] == []
    p18_score = next(c for c in report["cases"] if c["question_id"] == "P18")
    assert p18_score["behavior_correct"] is True
    for corrected_id in ("P07", "P30"):
        corrected_score = next(c for c in report["cases"] if c["question_id"] == corrected_id)
        assert corrected_score["behavior_correct"] is True


def test_p28_missing_stock_warning_matches_gold_date() -> None:
    cells, sources, vn30 = load_reference_tables()
    facts = build_pilot_fact_dataframe(
        [cell for cell in cells if cell["id"] != "MWG_eq0"], sources, vn30
    )
    store = build_fact_store(facts, vn30, keep_only=True, tickers=["MWG"])
    question = next(
        q for q in json.loads((ROOT / "benchmark/phase1/pilot_questions.json").read_text(encoding="utf-8"))
        if q["id"] == "P28"
    )
    answer = B0System(store, policy="default").answer(
        question["question"], question_date=question.get("question_date")
    )
    output = b0_answer_to_pipeline_output(answer, question_id="P28")
    gold = next(case for case in load_gold(ROOT / "benchmark/phase1/evaluation/gold.json")
                if case.question_id == "P28")
    assert output.warnings[0].period == "2023-12-31"
    assert score_batch([gold], [output.to_dict()]).behavior_correct_count == 1
