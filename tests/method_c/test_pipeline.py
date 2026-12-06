"""Bộ thực thi + pipeline LLM của Phương pháp C (LLM giả lập, không gọi mạng)."""

import json

import pytest

from fin_assistant.b0 import B0System
from fin_assistant.b0.output import answer_contract
from fin_assistant.method_c import PROMPT_SHA256, SYSTEM_PROMPT, MethodC, run_offline
from fin_assistant.pipelines import LLMConfig, MockLLMClient, Status, validate_output_contract
from fin_assistant.pipelines.logging import RunLogger

from .conftest import QDATE

CFG = LLMConfig(provider="mock", model="m", api_version="v1", temperature=0.0, seed=11)


def _strip(d):
    # Giả định do lớp hiểu câu ghi lại (B0: parser; C: LLM) — không thuộc bộ thực thi.
    d = {k: v for k, v in d.items() if k not in ("pipeline", "execution_meta", "details", "message")}
    d["interpreted_query"] = {k: v for k, v in d["interpreted_query"].items() if k != "assumptions"}
    return d


@pytest.mark.parametrize(
    "question, c_json",
    [
        ("Doanh thu 9 tháng đầu năm 2024 của AAA tăng bao nhiêu % so với cùng kỳ?",
         {"kind": "query", "metric": "net_revenue", "tickers": ["AAA"], "period": "9M2024", "change": "yoy"}),
        ("ROE 4 quý gần nhất của AAA quý 3/2024?",
         {"kind": "query", "metric": "roe_ttm", "tickers": ["AAA"], "period": "TTM@2024-09-30"}),
        ("Doanh thu thuần của NHA quý 3/2024?",
         {"kind": "query", "metric": "net_revenue", "tickers": ["NHA"], "period": "2024Q3"}),
    ],
)
def test_same_query_same_output_as_b0(store, question, c_json):
    """C và B0 dùng chung bộ thực thi + đường xuất: cùng truy vấn → cùng đầu ra (trừ siêu dữ liệu)."""
    b0 = answer_contract(B0System(store), question, question_id="Q", question_date=QDATE)
    c = run_offline(store, c_json, question=question, question_id="Q", question_date=QDATE)
    assert b0.details["query"]["transform"] == c.details["c_request"]["query"]["transform"]
    assert _strip(c.to_dict()) == _strip(b0.to_dict())
    assert c.pipeline == "C" and validate_output_contract(c) == []


def test_bank_net_revenue_is_clarified_by_the_library(store):
    out = run_offline(store, {"kind": "query", "metric": "net_revenue", "tickers": ["NHA"], "period": "FY2024"},
                      question="Doanh thu thuần NHA năm 2024?", question_id="Q", question_date=QDATE)
    assert out.status is Status.NEEDS_CLARIFICATION
    assert {"net_interest_income", "total_operating_income"} <= set(out.candidates)
    assert out.warnings[0].code.value == "bank_no_net_revenue"


def test_clarify_and_unsupported_outputs(store):
    clar = run_offline(store, {"kind": "clarify", "metric": "net_revenue", "ticker": "AAA",
                               "candidates": ["2024Q4", "FY2024"], "reason": "Quý IV hay cả năm?"},
                       question="Doanh thu AAA cuối năm 2024?", question_id="Q", question_date=QDATE)
    assert clar.status is Status.NEEDS_CLARIFICATION and clar.metric == "net_revenue"
    assert clar.candidates == ("2024Q4", "FY2024") and validate_output_contract(clar) == []
    uns = run_offline(store, {"kind": "unsupported", "category": "multi_metric", "reason": "hai chỉ số"},
                      question="Doanh thu và LNST của AAA?", question_id="Q", question_date=QDATE)
    assert uns.status is Status.NOT_APPLICABLE and uns.value is None
    assert uns.details["c_outcome"] == "unsupported:multi_metric" and validate_output_contract(uns) == []


def _responder(*texts):
    calls = {"n": 0, "prompts": []}

    def respond(system, user, cfg):
        calls["prompts"].append(user)
        calls["n"] += 1
        return texts[min(calls["n"], len(texts)) - 1]

    return respond, calls


def test_first_pass_failure_has_no_output_and_counts_call(store):
    respond, calls = _responder('{"kind": "query", "metric": "npat", "tickers": ["AAA"], "period": "2024H1"}')
    res = MethodC(CFG, MockLLMClient(responder=respond), store).run_question("Q", "LNST nửa đầu 2024?",
                                                                             question_date=QDATE)
    assert not res.is_valid and res.output is None
    assert res.log_record.error_type == "c_language_error"
    assert "period_outside_language" in res.log_record.error_message
    assert res.log_record.num_llm_calls == 1 and calls["n"] == 1
    assert res.to_scorer_record()["status"] != "ok"  # vẫn có bản ghi để tính vào N


def test_repair_receives_only_error_message_and_succeeds(store, tmp_path):
    respond, calls = _responder(
        "không phải json",
        '{"kind": "query", "metric": "gross_margin", "tickers": ["AAA"], "period": "FY2024", "change": "yoy", '
        '"change_unit": "pct"}',
        '{"kind": "query", "metric": "gross_margin", "tickers": ["AAA"], "period": "FY2024", "change": "yoy"}',
    )
    logger = RunLogger(tmp_path / "c.jsonl")
    method = MethodC(CFG, MockLLMClient(responder=respond), store, logger=logger)
    res = method.run_question("Q", "Biên LN gộp AAA 2024 thay đổi bao nhiêu?", question_date=QDATE,
                              max_repair_calls_override=3, seed_override=22)
    assert res.is_valid and res.output.status is Status.OK
    assert res.output.metric == "gross_margin_yoy_pp" and res.output.unit == "pp"
    assert res.log_record.num_llm_calls == 3 and res.log_record.seed == 22
    assert len(json.loads(res.log_record.raw_response)) == 3
    assert [a["error_type"] for a in res.output.details["c_attempts"]] == ["json_parse_error", "c_language_error"]
    assert "custom_arithmetic" in calls["prompts"][2] and "1.1" not in calls["prompts"][2].split("[LỖI")[1]
    assert res.output.execution_meta.num_llm_calls == 3
    assert res.output.details["c_prompt"]["sha256"] == PROMPT_SHA256
    assert len((tmp_path / "c.jsonl").read_text(encoding="utf-8").splitlines()) == 1


def test_budget_is_respected(store):
    respond, calls = _responder("{bad")
    res = MethodC(CFG, MockLLMClient(responder=respond), store).run_question(
        "Q", "?", question_date=QDATE, max_repair_calls_override=2)
    assert calls["n"] == 3 and res.log_record.num_llm_calls == 3 and res.log_record.error_type == "json_parse_error"


def test_unsupported_from_llm_is_a_valid_output(store):
    respond, _ = _responder('{"kind": "unsupported", "category": "non_data_question", "reason": "tư vấn đầu tư"}')
    res = MethodC(CFG, MockLLMClient(responder=respond), store).run_question("Q", "Có nên mua AAA?")
    assert res.is_valid and res.output.status is Status.NOT_APPLICABLE
    assert res.output.details["c_outcome"] == "unsupported:non_data_question"


def test_user_prompt_lists_tickers_of_the_store_only(store):
    respond, calls = _responder('{"kind": "query", "metric": "npat", "tickers": ["AAA"]}')
    MethodC(CFG, MockLLMClient(responder=respond), store).run_question("Q", "LNST AAA?", question_date=QDATE)
    assert "available_tickers: ['AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'NEW', 'NHA']" in calls["prompts"][0]


def test_prompt_has_no_benchmark_content_and_does_not_impersonate_other_methods():
    for real in ("FPT", "HPG", "MWG", "VCB", "TCB", "D2R", "SYN_A", "SYN_E"):
        assert real not in SYSTEM_PROMPT
    # runner GĐ3 và các test của TV3 định tuyến mock theo các chuỗi này
    assert "Phương pháp A" not in SYSTEM_PROMPT and "Phương pháp B" not in SYSTEM_PROMPT
    for metric in ("net_revenue", "roe_ttm", "liabilities_to_equity", "bank_toi"):
        assert f"| {metric} |" in SYSTEM_PROMPT
