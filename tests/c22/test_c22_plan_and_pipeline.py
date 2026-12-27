"""Kiểm thử offline cho lược đồ, verifier, executor và pipeline ``c-query-2.2``."""

from __future__ import annotations

import json
from typing import Any

import pytest

from fin_assistant.c22 import (
    MethodC22,
    c22_response_json_schema,
    parse_c22_response,
    run_c22_offline,
    verify_c22_response,
)
from fin_assistant.method_c.language import CLanguageError
from fin_assistant.pipelines.config import LLMConfig
from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.pipelines.llm_client import MockLLMClient
from tests.c22.conftest import QDATE


def _aaa_4step_payload() -> dict[str, Any]:
    return {
        "decomposition": {
            "intent": "derived_metric",
            "tickers": ["AAA"],
            "periods": ["2024Q3"],
            "ownership_scope": "not_applicable",
            "expected_unit": "ratio",
            "sub_questions": [
                "Tra doanh thu thuần AAA 2024Q3",
                "Tra lợi nhuận gộp AAA 2024Q3",
                "Lấy Q1 trừ Q2 để ra giá vốn",
                "Chia Q2 cho Q3",
            ],
        },
        "plan": {
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3", "unit": "VND"},
                {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3", "unit": "VND"},
                {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "VND"},
                {"step_id": "Q4", "op": "divide", "operands": ["Q2", "Q3"], "depends_on": ["Q2", "Q3"], "unit": "ratio"},
            ],
            "output_step": "Q4",
            "output_ticker": "AAA",
            "output_period": "2024Q3",
            "output_metric": "formula",
            "output_unit": "ratio",
        },
    }


def test_c22_aaa_4step_multistep_calculation(store) -> None:
    q = "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?"
    out = run_c22_offline(
        store,
        _aaa_4step_payload(),
        question=q,
        question_id="SYN_AAA_4STEP",
        question_date=QDATE,
        verify=True,
    )
    assert validate_output_contract(out) == []
    assert out.status.value == "ok"
    assert out.unit == "ratio"
    assert out.value == pytest.approx(450.0 / 1050.0)
    assert (out.ticker, out.period) == ("AAA", "2024Q3")
    assert len(out.inputs) == 2
    assert all(ref.source_ref for ref in out.inputs)
    trace = out.details["c22_trace"]
    assert len(trace["steps"]) == 4
    assert trace["first_error_step"] is None


def test_c22_chained_sub_and_avg_and_diff_pp(store) -> None:
    sub_plan = {
        "decomposition": {"intent": "derived_metric", "tickers": ["AAA"], "periods": ["2024Q3"], "ownership_scope": "total", "expected_unit": "VND", "sub_questions": ["Q1-Q2-Q3"]},
        "plan": {
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q3", "op": "lookup", "metric": "npat", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q4", "op": "subtract", "operands": ["Q1", "Q2"]},
                {"step_id": "Q5", "op": "subtract", "operands": ["Q4", "Q3"]},
            ],
            "output_step": "Q5",
            "output_unit": "VND",
        },
    }
    out_sub = run_c22_offline(store, sub_plan, question="Doanh thu thuần trừ lợi nhuận gộp trừ LNST AAA 2024Q3", question_id="SUB", question_date=QDATE)
    assert out_sub.status.value == "ok"
    assert out_sub.value == pytest.approx(890e9)
    assert out_sub.unit == "VND"

    avg_plan = {
        "decomposition": {"intent": "derived_metric", "tickers": ["AAA"], "periods": ["2024Q3", "2023Q3"], "ownership_scope": "not_applicable", "expected_unit": "VND", "sub_questions": ["avg"]},
        "plan": {
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2023Q3"},
                {"step_id": "Q3", "op": "avg", "operands": ["Q1", "Q2"]},
            ],
            "output_step": "Q3",
            "output_unit": "VND",
        },
    }
    out_avg = run_c22_offline(store, avg_plan, question="Trung bình cộng lợi nhuận gộp quý 3/2024 và quý 3/2023 của AAA", question_id="AVG", question_date=QDATE)
    assert out_avg.status.value == "ok"
    assert out_avg.value == pytest.approx(405e9)

    diff_pp_plan = {
        "decomposition": {"intent": "derived_metric", "tickers": ["AAA"], "periods": ["2024Q3", "2023Q3"], "ownership_scope": "not_applicable", "expected_unit": "pp", "sub_questions": ["diff_pp"]},
        "plan": {
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "lookup", "metric": "gross_margin", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q2", "op": "lookup", "metric": "gross_margin", "tickers": ["AAA"], "period": "2023Q3"},
                {"step_id": "Q3", "op": "diff_pp", "operands": ["Q1", "Q2"]},
            ],
            "output_step": "Q3",
            "output_unit": "pp",
        },
    }
    out_pp = run_c22_offline(store, diff_pp_plan, question="Biên lợi nhuận gộp AAA quý 3/2024 tăng bao nhiêu điểm phần trăm so với quý 3/2023?", question_id="PP", question_date=QDATE, verify=True)
    assert out_pp.status.value == "ok"
    assert out_pp.unit == "pp"


@pytest.mark.parametrize(
    "bad_plan",
    [
        {  # Cycle
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "subtract", "operands": ["Q2", "Q2"]},
                {"step_id": "Q2", "op": "add", "operands": ["Q1", "Q1"]},
            ],
            "output_step": "Q2",
        },
        {  # Missing ref / numeric literal
            "kind": "plan",
            "steps": [
                {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"},
                {"step_id": "Q2", "op": "subtract", "operands": ["Q1", "100"]},
            ],
            "output_step": "Q2",
        },
        {  # Unknown op
            "kind": "plan",
            "steps": [{"step_id": "Q1", "op": "power", "operands": ["Q1", "Q1"]}],
            "output_step": "Q1",
        },
        {  # output_step not found
            "kind": "plan",
            "steps": [{"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"}],
            "output_step": "Q99",
        },
    ],
)
def test_c22_schema_rejects_invalid_dag_and_literals(bad_plan: dict[str, Any]) -> None:
    with pytest.raises(CLanguageError):
        parse_c22_response({"plan": bad_plan})


def test_c22_unit_mismatch_div_zero_and_missing_vs_unsupported(store) -> None:
    unit_bad = {
        "kind": "plan",
        "steps": [
            {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q2", "op": "lookup", "metric": "gross_margin", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q3", "op": "add", "operands": ["Q1", "Q2"]},
        ],
        "output_step": "Q3",
    }
    out_unit = run_c22_offline(store, unit_bad, question="Test unit", question_id="U1", question_date=QDATE)
    assert out_unit.status.value == "not_meaningful"
    assert out_unit.warnings[-1].code.value == "metric_not_applicable"

    div_zero = {
        "kind": "plan",
        "steps": [
            {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q3", "op": "subtract", "operands": ["Q2", "Q2"]},
            {"step_id": "Q4", "op": "divide", "operands": ["Q1", "Q3"]},
        ],
        "output_step": "Q4",
    }
    out_zero = run_c22_offline(store, div_zero, question="Test zero", question_id="Z1", question_date=QDATE)
    assert out_zero.status.value == "not_meaningful"
    assert out_zero.warnings[-1].code.value == "denominator_near_zero"

    missing_plan = {
        "kind": "plan",
        "steps": [
            {"step_id": "Q1", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2023Q3"},
            {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"]},
        ],
        "output_step": "Q3",
    }
    out_miss = run_c22_offline(store, missing_plan, question="Test unpublished", question_id="M1", question_date="2023-11-15")
    assert validate_output_contract(out_miss) == []
    assert out_miss.status.value == "missing_data"
    assert out_miss.details["c22_trace"]["first_error_step"] == "Q1"

    unsup_plan = {
        "kind": "unsupported",
        "category": "metric_outside_catalog",
        "tickers": ["AAA"],
        "period": "2024Q3",
        "reason": "Ngoài danh mục.",
    }
    out_unsup = run_c22_offline(store, unsup_plan, question="EV/EBITDA của AAA?", question_id="UN1", question_date=QDATE)
    assert validate_output_contract(out_unsup) == []
    assert out_unsup.status.value == "not_applicable"
    assert out_unsup.details["c_outcome"] == "unsupported:metric_outside_catalog"


def test_c22_verifier_catches_directions_units_periods_and_roe_conflict(store) -> None:
    known = set(store.tickers())

    # 1. Đảo chiều trừ (gross_profit - net_revenue khi đề hỏi "doanh thu thuần trừ lợi nhuận gộp")
    rev_sub = _aaa_4step_payload()
    rev_sub["plan"]["steps"][2]["operands"] = ["Q2", "Q1"]
    issues = verify_c22_response(
        "Tính doanh thu thuần trừ lợi nhuận gộp của AAA quý 3/2024",
        parse_c22_response(rev_sub),
        known_tickers=known,
    )
    assert any(i.code == "subtraction_direction_mismatch" for i in issues)

    # 2. Đảo tử/mẫu số (giá vốn chia cho lợi nhuận gộp)
    rev_div = _aaa_4step_payload()
    rev_div["plan"]["steps"][3]["operands"] = ["Q3", "Q2"]
    issues_div = verify_c22_response(
        "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?",
        parse_c22_response(rev_div),
        known_tickers=known,
    )
    assert any(i.code == "division_direction_mismatch" for i in issues_div)

    # 3. Hỏi điểm % nhưng chọn pct_change
    bad_pp = {
        "kind": "plan",
        "steps": [
            {"step_id": "Q1", "op": "lookup", "metric": "gross_margin", "tickers": ["AAA"], "period": "2024Q3"},
            {"step_id": "Q2", "op": "lookup", "metric": "gross_margin", "tickers": ["AAA"], "period": "2023Q3"},
            {"step_id": "Q3", "op": "pct_change", "operands": ["Q1", "Q2"], "unit": "ratio"},
        ],
        "output_step": "Q3",
        "output_unit": "ratio",
    }
    issues_pp = verify_c22_response(
        "Biên lợi nhuận gộp AAA quý 3/2024 tăng bao nhiêu điểm phần trăm so với quý 3/2023?",
        parse_c22_response(bad_pp),
        known_tickers=known,
    )
    assert any(i.code == "unit_mismatch" for i in issues_pp)

    # 4. Nhầm quý riêng vs lũy kế + sai năm + sai mã
    bad_pq = {
        "kind": "plan",
        "steps": [
            {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["BBB"], "period": "9M2022"},
        ],
        "output_step": "Q1",
    }
    issues_pq = verify_c22_response(
        "Doanh thu thuần riêng quý 3/2024 của AAA là bao nhiêu?",
        parse_c22_response(bad_pq),
        known_tickers=known,
    )
    codes = {i.code for i in issues_pq}
    assert {"ticker_not_in_question", "period_not_in_question", "quarter_vs_ytd_mismatch"}.issubset(codes)

    # 5. Xung đột ROE mẹ vs toàn tập đoàn phải trả clarify có giữ ticker/period
    bad_roe = {
        "kind": "plan",
        "steps": [{"step_id": "Q1", "op": "lookup", "metric": "roe_ttm", "tickers": ["AAA"], "period": "FY2024"}],
        "output_step": "Q1",
    }
    issues_roe = verify_c22_response(
        "ROE toàn tập đoàn trên vốn cổ đông mẹ năm 2024 của AAA là bao nhiêu?",
        parse_c22_response(bad_roe),
        known_tickers=known,
    )
    assert any(i.code == "ownership_scope_conflict" for i in issues_roe)

    bad_clarify_ctx = {
        "kind": "clarify",
        "metric": "roe_ttm",
        "candidates": ["roe_ttm", "roe_total"],
        "reason": "Chọn cơ sở.",
    }
    issues_ctx = verify_c22_response(
        "ROE toàn tập đoàn trên vốn cổ đông mẹ năm 2024 của AAA là bao nhiêu?",
        parse_c22_response(bad_clarify_ctx),
        known_tickers=known,
    )
    assert sum(i.code == "clarify_missing_context" for i in issues_ctx) == 2


@pytest.mark.parametrize(
    ("question", "wrong_period", "repair_hint"),
    [
        ("ROE 2024 của AAA theo hợp nhất toàn bộ hay cổ đông mẹ?", "2024", "thiếu loại kỳ"),
        ("ROE 2024 của AAA theo hợp nhất toàn bộ hay cổ đông mẹ?", "2024Q4", "chỉ nêu năm 2024"),
    ],
)
def test_c22_repairs_clarification_period(store, question, wrong_period, repair_hint) -> None:
    plan = {
        "kind": "clarify",
        "metric": "roe_ttm",
        "tickers": ["AAA"],
        "period": wrong_period,
        "candidates": ["roe_ttm", "roe_total"],
        "reason": "Chọn phạm vi ROE.",
    }
    prompts = []

    def responder(_system, prompt, _config):
        prompts.append(prompt)
        return json.dumps({"plan": plan if len(prompts) == 1 else {**plan, "period": "FY2024"}})

    pipe = MethodC22(LLMConfig(model="mock", max_repair_calls=1), MockLLMClient(responder=responder), store)
    result = pipe.run_question("SYN_ROE_PERIOD", question, question_date=QDATE)

    assert result.is_valid
    assert result.output is not None
    assert result.output.status.value == "needs_clarification"
    assert result.output.period == "FY2024"
    assert len(prompts) == 2
    assert repair_hint in prompts[1]
    assert "[JSON LƯỢT TRƯỚC CỦA BẠN]" in prompts[1]

    quarter_plan = parse_c22_response({"plan": {**plan, "period": "2024Q4"}})
    for explicit in ("quý 4 năm 2024", "2024Q4", "31/12/2024"):
        assert not verify_c22_response(
            f"ROE {explicit} của AAA theo hợp nhất toàn bộ hay cổ đông mẹ?",
            quarter_plan,
            known_tickers={"AAA"},
        )


def test_c22_pipeline_repair_and_single_step_passthrough(store) -> None:
    bad_rev = _aaa_4step_payload()
    bad_rev["plan"]["steps"][3]["operands"] = ["Q3", "Q2"]  # Lần 1 đảo tử/mẫu -> verifier bắt lỗi
    good = _aaa_4step_payload()
    calls = {"n": 0}

    def responder(_sys: str, user_prompt: str, _cfg: LLMConfig) -> str:
        calls["n"] += 1
        if "LỖI KẾ HOẠCH LƯỢT TRƯỚC" in user_prompt:
            return json.dumps(good, ensure_ascii=False)
        return json.dumps(bad_rev, ensure_ascii=False)

    cfg = LLMConfig(model="mock-3b", max_repair_calls=2)
    pipe = MethodC22(cfg, MockLLMClient(responder=responder), store)

    q = "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?"
    res_repair = pipe.run_question(
        question_id="SYN_REPAIR",
        question_text=q,
        question_date=QDATE,
    )
    assert res_repair.is_valid
    assert res_repair.output is not None
    assert res_repair.output.value == pytest.approx(450.0 / 1050.0)
    assert res_repair.log_record.num_llm_calls == 2
    assert res_repair.output.details["c_attempts"][0]["stage"] == "verifier"

    res_first = pipe.run_question(
        question_id="SYN_FIRST",
        question_text=q,
        question_date=QDATE,
        max_repair_calls_override=0,
    )
    assert not res_first.is_valid
    assert res_first.log_record.error_type == "c22_verification_error"
    assert res_first.log_record.num_llm_calls == 1

    # Kiểm tra tra cứu 1 bước giữ nguyên metric & period chuẩn của c-query-1.0
    single_step = {
        "decomposition": {"intent": "lookup", "tickers": ["AAA"], "periods": ["2024Q3"], "ownership_scope": "not_applicable", "expected_unit": "VND", "sub_questions": ["lookup"]},
        "plan": {
            "kind": "plan",
            "steps": [{"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3"}],
            "output_step": "Q1",
        },
    }
    out_single = run_c22_offline(store, single_step, question="Doanh thu thuần AAA quý 3/2024?", question_id="S1", question_date=QDATE, verify=True)
    assert validate_output_contract(out_single) == []
    assert out_single.metric == "net_revenue"
    assert out_single.period == "2024Q3"
    assert out_single.value == pytest.approx(1500e9)

    schema = c22_response_json_schema()
    assert schema["required"] == ["decomposition", "plan"]
