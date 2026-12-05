"""Kiểm thử Phương pháp A, Phương pháp B, bảng wide và adapter Dev GĐ2 (TV3)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from fin_assistant.etl.pilot_snapshot import ROOT, load_reference_tables
from fin_assistant.evaluation import GoldCase, score_batch
from fin_assistant.pipelines import (
    LLMConfig,
    MethodAPipeline,
    MethodBPipeline,
    MockLLMClient,
    RunLogger,
    Status,
    build_wide_table,
    create_llm_client,
    dev_case_to_gold_dict,
    load_llm_config,
)
from fin_assistant.pipelines.llm_client import OpenAICompatibleClient


def test_ollama_config_creates_openai_compatible_client() -> None:
    cfg = load_llm_config(ROOT / "configs/llm.ollama.json")
    client = create_llm_client(cfg)
    assert isinstance(client, OpenAICompatibleClient)


def test_build_wide_table_respects_as_of_and_report_version() -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    wide = build_wide_table(facts, vn30, as_of="2026-11-22")

    assert not wide.empty
    assert {"FPT", "HPG", "MWG", "VCB", "TCB"}.issubset(set(wide["ticker"]))
    fpt_q4 = wide[(wide["ticker"] == "FPT") & (wide["period"] == "2024Q4")]
    assert len(fpt_q4) == 1
    assert fpt_q4["net_revenue"].iloc[0] == 17_607_817_805_892.0
    refs = json.loads(fpt_q4["source_refs_json"].iloc[0])
    assert "net_revenue" in refs


def test_method_a_and_method_b_run_batch_and_score(tmp_path: Path) -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(provider="mock", model="mock-qwen", api_version="v1", temperature=0.0, seed=42)

    questions = [
        {
            "question_id": "Q1",
            "question": "Doanh thu thuần quý 4/2024 của FPT là bao nhiêu?",
            "question_date": "2026-11-22",
        },
        {
            "question_id": "Q2",
            "question": "Doanh thu thuần năm 2024 của ngân hàng VCB là bao nhiêu?",
            "question_date": "2026-11-22",
        },
    ]

    def mock_a(_sys: str, user: str, _cfg: LLMConfig) -> str:
        if "Q1" in user:
            return json.dumps(
                {
                    "python_code": (
                        "row = df[(df['ticker']=='FPT') & (df['period']=='2024Q4')]\n"
                        "result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_revenue', "
                        "'ticker': 'FPT', 'period': '2024Q4', 'value': float(row['net_revenue'].iloc[0]), "
                        "'unit': 'VND'}\n"
                    )
                }
            )
        return json.dumps(
            {
                "status": "needs_clarification",
                "answer_type": "action",
                "metric": "net_revenue",
                "ticker": "VCB",
                "period": "FY2024",
                "candidates": ["net_interest_income", "total_operating_income"],
                "warnings": [
                    {
                        "code": "bank_no_net_revenue",
                        "message": "VCB là ngân hàng, không có doanh thu thuần.",
                        "ticker": "VCB",
                        "period": "FY2024",
                        "item_code": "IS.NET_REVENUE",
                        "severity": "warning",
                    }
                ],
            }
        )

    def mock_b(_sys: str, user: str, _cfg: LLMConfig) -> str:
        if "Q1" in user:
            return json.dumps(
                {
                    "python_code": "res = get_metric('net_revenue', 'FPT', '2024Q4')\nresult = to_dict(res)"
                }
            )
        return json.dumps(
            {
                "python_code": "res = get_metric('net_revenue', 'VCB', '2024Q4')\nresult = to_dict(res)"
            }
        )

    pipe_a = MethodAPipeline(
        cfg, MockLLMClient(responder=mock_a), facts_df=facts, companies_df=vn30,
        logger=RunLogger(tmp_path / "a.jsonl"),
    )
    pipe_b = MethodBPipeline(
        cfg, MockLLMClient(responder=mock_b), facts_df=facts, companies_df=vn30,
        logger=RunLogger(tmp_path / "b.jsonl"),
    )

    res_a = pipe_a.run_batch(questions)
    res_b = pipe_b.run_batch(questions)

    assert all(r.is_valid for r in res_a)
    assert all(r.is_valid for r in res_b)
    assert res_a[0].output is not None and res_a[0].output.value == 17_607_817_805_892.0
    assert res_b[0].output is not None and res_b[0].output.value == 17_607_817_805_892.0
    assert res_b[1].output is not None and res_b[1].output.status is Status.NEEDS_CLARIFICATION
    assert res_b[1].output.execution_meta is not None
    assert res_b[1].output.execution_meta.sandbox_used is True

    gold = [
        GoldCase.from_dict(
            {
                "question_id": "Q1",
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue",
                "ticker": "FPT",
                "period": "2024Q4",
                "value": 17_607_817_805_892.0,
                "unit": "VND",
                "abs_tol": 1.0,
                "rel_tol": 0.0,
            }
        ),
        GoldCase.from_dict(
            {
                "question_id": "Q2",
                "status": "needs_clarification",
                "answer_type": "action",
                "metric": "net_revenue",
                "ticker": "VCB",
                "required_warning_codes": ["bank_no_net_revenue"],
            }
        ),
    ]
    score_a = score_batch(gold, [r.to_scorer_record() for r in res_a]).to_dict()
    score_b = score_batch(gold, [r.to_scorer_record() for r in res_b]).to_dict()
    assert score_a["behavior_accuracy"] == 1.0
    assert score_b["behavior_accuracy"] == 1.0


def test_method_b_self_repair_budget_recovers_syntax_error() -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(
        provider="mock", model="mock-qwen", api_version="v1", temperature=0.0, seed=42, max_repair_calls=1
    )
    calls = {"n": 0}

    def flaky_b(_sys: str, _user: str, _cfg: LLMConfig) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return json.dumps({"python_code": "result = (1 + )"})
        return json.dumps(
            {"python_code": "res = get_metric('net_revenue', 'FPT', '2024Q4')\nresult = to_dict(res)"}
        )

    pipe_b = MethodBPipeline(cfg, MockLLMClient(responder=flaky_b), facts_df=facts, companies_df=vn30)
    res = pipe_b.run_question("Q1", "Doanh thu FPT Q4/2024", question_date="2026-11-22")
    assert res.is_valid
    assert res.log_record.num_llm_calls == 2


def test_dev_phase2_cases_convert_to_valid_gold_cases() -> None:
    for path in (
        ROOT / "benchmark/dev/phase2/cases.json",
        ROOT / "benchmark/dev/phase2/real-cases.json",
    ):
        raw = json.loads(path.read_text(encoding="utf-8"))
        for item in raw:
            gc = GoldCase.from_dict(dev_case_to_gold_dict(item))
            assert gc.question_id == item["id"]
