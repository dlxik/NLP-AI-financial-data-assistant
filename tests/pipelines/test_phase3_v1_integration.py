"""Kiểm thử tích hợp GĐ3 với Snapshot v1.0 wide schema, đủ 6 phương pháp và script đóng băng build."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd

from fin_assistant.etl.pilot_snapshot import ROOT, load_reference_tables
from fin_assistant.etl.vn30_etl import build_vn30_long_dataframe, build_wide_dataframe
from fin_assistant.pipelines import (
    LLMConfig,
    MethodAPipeline,
    MockLLMClient,
    execute_phase3_plan,
    normalize_wide_dataframe,
)
from scripts.freeze_phase3_builds import freeze_phase3_builds, sha256_file
from tests.etl.test_vn30_etl_v1 import _make_mock_vci_bundle


def test_method_a_consumes_tv1_snapshot_v1_wide_schema_with_point_in_time() -> None:
    _, _, vn30 = load_reference_tables()
    elig = [("FPT", "non_financial"), ("VCB", "bank")]
    vn30_sub = vn30[vn30["ticker"].isin(["FPT", "VCB"])].copy()
    long_df = build_vn30_long_dataframe(vn30_sub, _make_mock_vci_bundle(elig))
    wide_v1 = build_wide_dataframe(long_df)

    # Kiểm tra chuẩn hóa schema TV1 -> schema nội bộ Phương pháp A và lọc point-in-time.
    norm_before_q4 = normalize_wide_dataframe(wide_v1, as_of="2025-01-01")
    assert "2024Q4" not in set(norm_before_q4["period"])
    assert "2024Q3" in set(norm_before_q4["period"])

    cfg = LLMConfig(provider="mock", model="qwen2.5:3b", api_version="v1", temperature=0.0, seed=11)

    def mock_a(_sys: str, _user: str, _cfg: LLMConfig) -> str:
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

    pipe_a = MethodAPipeline(cfg, MockLLMClient(responder=mock_a), wide_df=wide_v1)
    res = pipe_a.run_question("Q_V1", "Doanh thu FPT Q4/2024?", question_date="2025-04-01")
    assert res.is_valid, res.validation_errors
    assert res.output is not None
    assert res.output.value == 10_000e9


def test_execute_phase3_plan_supports_all_six_methods_and_wide_csv(tmp_path: Path) -> None:
    _, _, vn30 = load_reference_tables()
    elig = [("FPT", "non_financial"), ("VCB", "bank")]
    vn30_sub = vn30[vn30["ticker"].isin(["FPT", "VCB"])].copy()
    long_df = build_vn30_long_dataframe(vn30_sub, _make_mock_vci_bundle(elig))
    wide_v1 = build_wide_dataframe(long_df)

    cfg = LLMConfig(
        provider="mock",
        model="qwen2.5:3b",
        api_version="v1",
        temperature=0.0,
        seed=11,
        context_window_tokens=65_536,
    )
    plan = {
        "version": 1,
        "jobs": [
            {"job_id": "B0.first_pass.1.D1", "method": "B0", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 0},
            {"job_id": "A.first_pass.1.D1", "method": "A", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 1},
            {"job_id": "B.first_pass.1.D1", "method": "B", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 1},
            {"job_id": "C.first_pass.1.D1", "method": "C", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 1},
            {"job_id": "B1.first_pass.1.D1", "method": "B1", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 1},
            {"job_id": "D.first_pass.1.D1", "method": "D", "mode": "first_pass", "run": 1, "seed": 11, "question_id": "D1", "max_llm_calls": 1},
        ],
    }
    packets = [
        {
            "question_id": "D1",
            "question": "Doanh thu thuần riêng quý IV/2024 của FPT là bao nhiêu VND?",
            "question_date": "2025-04-01",
        }
    ]
    plan_path = tmp_path / "plan.json"
    pkt_path = tmp_path / "questions.for-runner.json"
    raw_out = tmp_path / "raw.jsonl"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    pkt_path.write_text(json.dumps(packets, ensure_ascii=False), encoding="utf-8")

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
            return json.dumps(
                {"python_code": "res = get_metric('net_revenue', 'FPT', '2024Q4')\nresult = to_dict(res)"}
            )
        if "Phương pháp C" in sys_prompt:
            return json.dumps(
                {"op": "lookup", "metric": "net_revenue", "tickers": ["FPT"], "period": "2024Q4"}
            )
        if "BẢNG SQL CHỈ ĐỌC" in sys_prompt:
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
        return json.dumps(
            {
                "status": "ok",
                "answer_type": "single",
                "metric": "net_revenue",
                "ticker": "FPT",
                "period": "2024Q4",
                "value": 10_000e9,
                "unit": "VND",
            }
        )

    summary = execute_phase3_plan(
        plan_path=plan_path,
        questions_path=pkt_path,
        facts_df=long_df,
        companies_df=vn30_sub,
        llm_config=cfg,
        llm_client=MockLLMClient(responder=unified_mock),
        raw_out_path=raw_out,
        wide_df=wide_v1,
    )
    assert summary["total_jobs_executed"] == 6
    assert summary["counts_by_method"] == {"B0": 1, "A": 1, "B": 1, "C": 1, "B1": 1, "D": 1}

    rows = [json.loads(line) for line in raw_out.read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in rows:
        assert r["error_type"] is None, r
        assert r["output"]["value"] == 10_000e9


def test_freeze_phase3_builds_hashes_match_committed_artifacts(tmp_path: Path) -> None:
    manifest = freeze_phase3_builds(
        prompts_dir=tmp_path / "prompts",
        config_path=ROOT / "configs/llm.phase3.ollama.json",
        manifest_out=tmp_path / "manifest.json",
    )
    assert len(manifest["builds"]) == 4
    committed = json.loads((ROOT / "configs/phase3_builds_manifest.json").read_text(encoding="utf-8"))
    by_method = {item["method"]: item for item in committed["builds"]}
    assert by_method["B0"]["version"] == "b0-1.2"
    assert by_method["B0"]["artifact"] == {
        "path": "artifacts/tv2/b0-1.2.zip",
        "sha256": "7fb96c9a18d9b5d2126af1d0c08947a9569ce1fb184ed544e5cb2ffaaab8b5f5",
    }
    assert by_method["C"]["version"] == "c-1.0"
    assert by_method["C"]["artifact"] == {
        "path": "artifacts/tv2/c-1.0.zip",
        "sha256": "95901d62a5b3a1d71f60894d9190c51dfac5902672b24aa8372e92a5cb2b24e2",
    }
    assert by_method["C"]["prompt"] == {
        "path": "configs/prompts/method_c_v1.txt",
        "version": "c-prompt-1.0",
        "sha256": "29730ab6151a44f3a030b70fbfb0499ff5949dd4e8bc86815e0acb87c265dbb5",
    }
    for item in committed["builds"]:
        artifact_path = ROOT / item["artifact"]["path"]
        if artifact_path.is_file():
            assert sha256_file(artifact_path) == item["artifact"]["sha256"]
        elif item["method"] in {"A", "B"}:
            raise AssertionError(f"Thiếu artifact bắt buộc cho {item['method']}: {artifact_path}")
        if "prompt" in item:
            assert sha256_file(ROOT / item["prompt"]["path"]) == item["prompt"]["sha256"]

    if shutil.which("node"):
        # Kiểm tra cấu trúc builds hoàn toàn hợp lệ với verifyConfig khi gắn acceptance/snapshot giả lập.
        verify_builds = []
        for item in committed["builds"]:
            art_path = ROOT / item["artifact"]["path"]
            if art_path.is_file():
                verify_builds.append(item)
            else:
                # artifacts/tv2/*.zip bị gitignore trên nhánh TV3 khi chưa chạy freeze_tv2.py;
                # dùng tệp giả trong tmp_path để vẫn kiểm chứng cấu trúc verifyConfig.
                stub = tmp_path / f"{item['method']}.zip"
                stub.write_bytes(item["version"].encode("utf-8"))
                verify_builds.append({**item, "artifact": {"path": str(stub), "sha256": sha256_file(stub)}})

        protocol_url = (ROOT / "benchmark/phase3/protocol.mjs").as_uri()
        q_file = tmp_path / "q.json"
        g_file = tmp_path / "g.json"
        s_file = tmp_path / "s.csv"
        q_file.write_text('[{"id":"Q1","question":"test","question_date":"2026-11-22"}]', encoding="utf-8")
        g_file.write_text("[]", encoding="utf-8")
        s_file.write_text("a\n1\n", encoding="utf-8")
        cfg_obj = {
            "version": 1,
            "questions_sha256": sha256_file(q_file),
            "gold_sha256": sha256_file(g_file),
            "snapshot": {"path": str(s_file), "sha256": sha256_file(s_file)},
            "seeds": committed["seeds"],
            "repair_max_calls": committed["repair_max_calls"],
            "acceptance": {
                "phase2_reviewed_by": "TV5",
                "test_family_reviewed_by": "TV5",
                "gold_reviewed_by": "TV5",
                "snapshot_reviewed_by": "TV1",
                "execution_isolation_reviewed_by": "TV5",
                "questions_sha256": sha256_file(q_file),
                "gold_sha256": sha256_file(g_file),
                "snapshot_sha256": sha256_file(s_file),
            },
            "builds": verify_builds,
        }
        cfg_file = tmp_path / "cfg.json"
        cfg_file.write_text(json.dumps(cfg_obj), encoding="utf-8")
        js = f"import {{read, verifyConfig}} from '{protocol_url}'; verifyConfig(read({json.dumps(str(cfg_file))}));"
        proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
