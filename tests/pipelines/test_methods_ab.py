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


def test_ollama_client_uses_method_specific_response_format(monkeypatch: object) -> None:
    import urllib.request

    from fin_assistant.method_c.pipeline import MethodCPipeline
    from fin_assistant.pipelines import MethodDPipeline, PilotPipelineRunner

    ollama_cfg = load_llm_config(ROOT / "configs/llm.phase3.ollama.json")
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    captured_requests: list[tuple[str, dict[str, object]]] = []

    def _next_reply(body: dict[str, object]) -> str:
        fmt = body.get("format")
        first_props: dict[str, object] = {}
        if isinstance(fmt, dict) and isinstance(fmt.get("oneOf"), list) and fmt["oneOf"]:
            first_props = fmt["oneOf"][0].get("properties", {})
        if "python_code" in first_props and "unwrap_single_rank" not in first_props:
            return json.dumps(
                {
                    "python_code": (
                        "row = df[(df['ticker']=='FPT') & (df['period']=='2024Q4')]\n"
                        "result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_revenue', "
                        "'ticker': 'FPT', 'period': '2024Q4', 'value': float(row['net_revenue'].iloc[0]), 'unit': 'VND'}"
                    )
                }
            )
        if "python_code" in first_props and "unwrap_single_rank" in first_props:
            return json.dumps(
                {"python_code": "res = get_metric('net_revenue', 'FPT', '2024Q4')\nresult = to_dict(res)"}
            )
        if first_props.get("kind") == {"const": "query"}:
            return json.dumps(
                {"kind": "query", "op": "lookup", "metric": "net_revenue", "tickers": ["FPT"], "period": "2024Q4"}
            )
        return json.dumps(
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue",
                "ticker": "FPT",
                "period": "2024Q4",
                "value": 17_607_817_805_892.0,
                "unit": "VND",
                "message": "ok",
            }
        )

    class _FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._data = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._data

        def __enter__(self) -> _FakeResponse:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    def _fake_urlopen(req: urllib.request.Request, timeout: float = 0.0) -> _FakeResponse:  # noqa: ARG001
        body = json.loads(req.data.decode("utf-8"))
        captured_requests.append((req.full_url, body))
        reply = _next_reply(body)
        return _FakeResponse(
            {
                "model": "qwen2.5:3b",
                "message": {"role": "assistant", "content": reply},
                "prompt_eval_count": 100,
                "eval_count": 20,
            }
        )

    assert hasattr(monkeypatch, "setattr")
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)  # type: ignore[attr-defined]
    client = create_llm_client(ollama_cfg)

    # 1) Direct client call on local Ollama hits /api/chat with num_ctx=8192 and format='json'.
    client.generate("sys", "user", ollama_cfg)
    url, body = captured_requests[-1]
    assert url == "http://127.0.0.1:11434/api/chat"
    assert body["options"]["num_ctx"] == 8192  # type: ignore[index]
    assert body["format"] == "json"

    # 2) Pilot keeps pilot_response schema (without maxItems=0 which breaks llama.cpp GBNF).
    res_pilot = PilotPipelineRunner(ollama_cfg, client).run_question(
        "Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22"
    )
    assert res_pilot.is_valid
    fmt_pilot = captured_requests[-1][1]["format"]
    assert isinstance(fmt_pilot, dict) and "oneOf" in fmt_pilot
    assert "maxItems" not in json.dumps(fmt_pilot)

    # 3) Method A uses schema allowing python_code.
    res_a = MethodAPipeline(ollama_cfg, client, facts_df=facts, companies_df=vn30).run_question(
        "Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22"
    )
    assert res_a.is_valid
    fmt_a = captured_requests[-1][1]["format"]
    assert "python_code" in fmt_a["oneOf"][0]["properties"]  # type: ignore[index]

    # 4) Method B uses schema allowing python_code + unwrap_single_rank.
    res_b = MethodBPipeline(ollama_cfg, client, facts_df=facts, companies_df=vn30).run_question(
        "Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22"
    )
    assert res_b.is_valid
    fmt_b = captured_requests[-1][1]["format"]
    assert "unwrap_single_rank" in fmt_b["oneOf"][0]["properties"]  # type: ignore[index]

    # 5) Method C uses c-query-1.0 schema.
    res_c = MethodCPipeline(ollama_cfg, client, facts_df=facts, companies_df=vn30).run_question(
        "Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22"
    )
    assert res_c.is_valid
    fmt_c = captured_requests[-1][1]["format"]
    assert fmt_c["oneOf"][0]["properties"]["kind"] == {"const": "query"}  # type: ignore[index]

    # 6) Method D uses schema allowing sql.
    res_d = MethodDPipeline(ollama_cfg, client, facts_df=facts, companies_df=vn30).run_question(
        "Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22"
    )
    assert res_d.is_valid
    fmt_d = captured_requests[-1][1]["format"]
    assert "sql" in fmt_d["oneOf"][0]["properties"]  # type: ignore[index]


def test_method_a_missing_status_triggers_repair_instead_of_crashing() -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(
        provider="mock", model="mock-qwen", api_version="v1", temperature=0.0, seed=11, max_repair_calls=1
    )
    calls = {"n": 0}

    def responder(_sys: str, _user: str, _cfg: LLMConfig) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return json.dumps({"metric": "net_revenue", "value": 123.0})
        return json.dumps(
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue",
                "ticker": "FPT",
                "period": "2024Q4",
                "value": 17_607_817_805_892.0,
                "unit": "VND",
                "message": "ok",
            }
        )

    pipe_a = MethodAPipeline(cfg, MockLLMClient(responder=responder), facts_df=facts, companies_df=vn30)
    res = pipe_a.run_question("Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22")
    assert res.is_valid
    assert res.log_record.num_llm_calls == 2
