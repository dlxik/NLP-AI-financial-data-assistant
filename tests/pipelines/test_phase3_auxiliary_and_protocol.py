"""Kiểm thử GĐ3: thí nghiệm phụ B1/D, Phương pháp C và giao thức protocol.mjs."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd

from fin_assistant.etl.pilot_snapshot import ROOT, load_reference_tables
from fin_assistant.pipelines import (
    LLMConfig,
    MethodB1Pipeline,
    MethodCPipeline,
    MethodDPipeline,
    MockLLMClient,
    Status,
    execute_phase3_plan,
    validate_readonly_sql,
)


def test_b1_passes_full_raw_csv_and_detects_context_overflow() -> None:
    csv_path = ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv"
    seen_prompts: list[str] = []

    def ok_b1(_sys: str, user: str, _cfg: LLMConfig) -> str:
        seen_prompts.append(user)
        return json.dumps(
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue",
                "ticker": "FPT",
                "period": "2024Q4",
                "value": 17_607_817_805_892.0,
                "unit": "VND",
            }
        )

    cfg_fit = LLMConfig(
        provider="mock", model="m", api_version="v1", temperature=0.0, seed=11,
        context_window_tokens=32_768,
    )
    b1_fit = MethodB1Pipeline.from_csv_file(cfg_fit, MockLLMClient(responder=ok_b1), csv_path)
    res_ok = b1_fit.run_question("Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22")
    assert res_ok.is_valid
    # Tuyệt đối không lọc dòng theo đáp án: cả HPG, MWG, VCB đều nằm trong prompt CSV thô.
    assert "HPG" in seen_prompts[0] and "MWG" in seen_prompts[0]

    cfg_small = LLMConfig(
        provider="mock", model="m", api_version="v1", temperature=0.0, seed=11,
        context_window_tokens=128, max_tokens=64,
    )
    b1_small = MethodB1Pipeline.from_csv_file(cfg_small, MockLLMClient(responder=ok_b1), csv_path)
    res_over = b1_small.run_question("Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22")
    assert not res_over.is_valid
    assert res_over.log_record.error_type == "context_window_exceeded"
    assert res_over.log_record.num_llm_calls == 0


def test_method_d_executes_readonly_sql_and_blocks_mutations() -> None:
    assert validate_readonly_sql("SELECT value FROM fact_financials LIMIT 1") is None
    for bad_sql in (
        "DROP TABLE fact_financials",
        "DELETE FROM fact_financials",
        "SELECT 1; DROP TABLE companies",
        "PRAGMA table_info(fact_financials)",
    ):
        assert validate_readonly_sql(bad_sql) is not None

    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(provider="mock", model="m", api_version="v1", temperature=0.0, seed=11)

    def mock_sql(_sys: str, _user: str, _cfg: LLMConfig) -> str:
        return json.dumps(
            {
                "sql": (
                    "SELECT value FROM fact_financials "
                    "WHERE ticker='FPT' AND fiscal_year=2024 AND fiscal_quarter=4 "
                    "AND period_type='Q' AND item_code='IS.NET_REVENUE' LIMIT 1"
                ),
                "metric": "net_revenue",
                "answer_type": "single",
                "ticker": "FPT",
                "period": "2024Q4",
                "unit": "VND",
            }
        )

    pipe_d = MethodDPipeline(cfg, MockLLMClient(responder=mock_sql), facts_df=facts, companies_df=vn30)
    res = pipe_d.run_question("Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22")
    assert res.is_valid
    assert res.output is not None
    assert res.output.value == 17_607_817_805_892.0


def test_method_c_executes_query_and_repairs_invalid_query() -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(
        provider="mock", model="m", api_version="v1", temperature=0.0, seed=11, max_repair_calls=1
    )
    calls = {"n": 0}

    def mock_c(_sys: str, _user: str, _cfg: LLMConfig) -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            return json.dumps({"op": "lookup", "metric": "nonexistent_metric", "tickers": ["FPT"]})
        return json.dumps(
            {"op": "lookup", "metric": "net_revenue", "tickers": ["FPT"], "period": "2024Q4"}
        )

    pipe_c = MethodCPipeline(cfg, MockLLMClient(responder=mock_c), facts_df=facts, companies_df=vn30)
    res = pipe_c.run_question("Q1", "Doanh thu FPT Q4/2024?", question_date="2026-11-22")
    assert res.is_valid
    assert res.output is not None
    assert res.output.status is Status.OK
    assert res.output.value == 17_607_817_805_892.0
    assert res.log_record.num_llm_calls == 2
    transcript = json.loads(res.log_record.raw_response)
    assert len(transcript) == 2


def test_phase3_protocol_runner_compatible_with_node_collect(tmp_path: Path) -> None:
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    cfg = LLMConfig(
        provider="mock", model="qwen2.5:3b", api_version="v1", temperature=0.0, seed=11,
        input_cost_per_1m=0.1, output_cost_per_1m=0.2,
    )

    plan = {
        "version": 1,
        "jobs": [
            {"job_id": "B0.first_pass.1.P02", "method": "B0", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "P02", "max_llm_calls": 0},
            {"job_id": "A.first_pass.1.P02", "method": "A", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "P02", "max_llm_calls": 1},
            {"job_id": "B.repair.1.P02", "method": "B", "mode": "repair", "run": 1, "seed": 11, "question_id": "P02", "max_llm_calls": 3},
            {"job_id": "C.first_pass.1.P02", "method": "C", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "P02", "max_llm_calls": 1},
        ],
    }
    packets = [
        {
            "question_id": "P02",
            "question": "Doanh thu thuần hợp nhất riêng quý IV/2024 của FPT là bao nhiêu VND?",
            "question_date": "2026-11-22",
        }
    ]
    plan_path = tmp_path / "plan.json"
    pkt_path = tmp_path / "questions.for-runner.json"
    raw_path = tmp_path / "raw.jsonl"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    pkt_path.write_text(json.dumps(packets, ensure_ascii=False), encoding="utf-8")

    b_calls = {"n": 0}

    def unified_mock(sys_prompt: str, _user: str, _cfg: LLMConfig) -> str:
        if "Phương pháp A" in sys_prompt:
            return json.dumps(
                {
                    "python_code": (
                        "row = df[(df['ticker']=='FPT') & (df['period']=='2024Q4')]\n"
                        "result = {'status': 'ok', 'answer_type': 'single', 'metric': 'net_revenue', "
                        "'ticker': 'FPT', 'period': '2024Q4', 'value': float(row['net_revenue'].iloc[0]), 'unit': 'VND'}\n"
                    )
                }
            )
        if "Phương pháp B" in sys_prompt:
            b_calls["n"] += 1
            if b_calls["n"] == 1:
                return "{bad json"
            return json.dumps(
                {"python_code": "res = get_metric('net_revenue', 'FPT', '2024Q4')\nresult = to_dict(res)"}
            )
        return json.dumps(
            {"op": "lookup", "metric": "net_revenue", "tickers": ["FPT"], "period": "2024Q4"}
        )

    summary = execute_phase3_plan(
        plan_path=plan_path,
        questions_path=pkt_path,
        facts_df=facts,
        companies_df=vn30,
        llm_config=cfg,
        llm_client=MockLLMClient(responder=unified_mock),
        raw_out_path=raw_path,
    )
    assert summary["total_jobs_executed"] == 4

    records = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(records) == 4
    b0_rec = records[0]
    assert b0_rec["execution_meta"]["num_llm_calls"] == 0
    assert b0_rec["execution_meta"]["total_tokens"] == 0
    b_rep = records[2]
    assert b_rep["execution_meta"]["num_llm_calls"] == 2
    assert len(json.loads(b_rep["raw_response"])) == 2

    if shutil.which("node"):
        protocol_url = (ROOT / "benchmark/phase3/protocol.mjs").as_uri()
        js = (
            f"import fs from 'node:fs'; "
            f"import {{collect}} from '{protocol_url}'; "
            f"const plan=JSON.parse(fs.readFileSync({json.dumps(str(plan_path))},'utf8')); "
            f"const recs=fs.readFileSync({json.dumps(str(raw_path))},'utf8').trim().split(/\\r?\\n/).map(JSON.parse); "
            f"const res=collect(plan,recs); "
            f"if(res.some(r=>r.collection_status!=='collected')){{console.error(res); process.exit(1);}}"
        )
        proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
