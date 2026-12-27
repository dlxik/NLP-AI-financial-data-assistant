"""Kiểm thử cấu hình 27B, Demo M5 service và harness tái lập GĐ4."""

from __future__ import annotations

import json
import sys
from csv import DictWriter
from pathlib import Path

from fin_assistant.c22.demo_service import (
    DEMO_PRESETS,
    attach_source_locators,
    build_synthetic_demo_store,
    format_input_rows,
    load_source_locators,
    run_custom_question,
    run_preset,
)
from fin_assistant.pipelines.config import load_llm_config
from fin_assistant.pipelines.contract import validate_output_contract

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_phase4_c22_eval import select_stratified_cases  # noqa: E402
from scripts.run_phase4_reproduce import reproduce  # noqa: E402


def test_27b_template_config_loads_cleanly() -> None:
    cfg = load_llm_config(ROOT / "configs/llm.phase4.27b.example.json")
    assert cfg.provider == "openai_compatible"
    assert cfg.api_key_env == "LLM_27B_API_KEY"
    assert cfg.temperature == 0.0
    assert cfg.context_window_tokens == 8192


def test_demo_m5_presets_and_traceability_fields() -> None:
    res_ok = run_preset("ok_multistep_aaa")
    assert res_ok["output"] is not None
    assert validate_output_contract(res_ok["output"]) == []
    assert res_ok["output"].status.value == "ok"
    assert len(res_ok["step_rows"]) == 4
    assert len(res_ok["input_rows"]) == 2
    assert all(row["source_report_id"].startswith("AAA_2024Q3") for row in res_ok["input_rows"])
    assert all(row["source_ref"] for row in res_ok["input_rows"])

    res_clarify = run_preset("clarify_bank_revenue")
    out_c = res_clarify["output"]
    assert validate_output_contract(out_c) == []
    assert out_c.status.value == "needs_clarification"
    assert out_c.ticker == "SYN_BANK"
    assert out_c.period == "FY2024"
    assert set(out_c.candidates) == {"net_interest_income", "total_operating_income"}

    res_miss = run_preset("missing_data_unpublished")
    out_m = res_miss["output"]
    assert validate_output_contract(out_m) == []
    assert out_m.status.value == "missing_data"
    assert out_m.details["c22_trace"]["first_error_step"] == "Q1"

    store, lookup = build_synthetic_demo_store()
    res_b0 = run_custom_question(
        "Doanh thu thuần AAA quý 3/2024?",
        question_id="DEMO_B0",
        question_date="2025-02-15",
        method="B0",
        store=store,
        source_report_lookup=lookup,
    )
    assert res_b0["output"].status.value == "ok"
    rows_b0 = format_input_rows(res_b0["output"], lookup)
    assert rows_b0[0]["source_report_id"] == "AAA_2024Q3_CONSOL_ORIG"
    assert "ok_real_fpt_roe" in DEMO_PRESETS


def test_demo_m5_pdf_locators_require_exact_evidence(tmp_path: Path) -> None:
    first, second = run_preset("ok_multistep_aaa")["input_rows"]
    common = {key: first[key] for key in ("source_report_id", "source_ref", "ticker", "unit")}
    fixture = {
        **common, "observed_value": str(first["value"]), "pdf_page": "7", "printed_page": "5",
        "line_code": "20", "verification_status": "verified", "line_locator_status": "verified",
        "source_url": "https://example.com/report.pdf",
    }
    unverified = {**fixture, "verification_status": "version_mismatch"}
    path = tmp_path / "locators.csv"
    def write(*entries):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = DictWriter(stream, fieldnames=list(fixture))
            writer.writeheader()
            writer.writerows(entries)

    write(fixture)
    matched, absent, different_value = attach_source_locators(
        [first, second, {**first, "value": first["value"] + 1}], load_source_locators(path),
    )
    assert (matched["pdf_page"], matched["printed_page"], matched["line_code"]) == ("7", "5", "20")
    assert matched["pdf_url"] == "https://example.com/report.pdf#page=7"
    assert absent["pdf_url"] == different_value["pdf_url"] == ""

    write(unverified)
    (cross_version,) = attach_source_locators([first], load_source_locators(path))
    assert cross_version["verification_status"] == "version_mismatch"
    assert cross_version["pdf_url"] == cross_version["pdf_page"] == ""

    write(fixture, {**fixture, "pdf_page": "8"})
    assert not load_source_locators(path)


def test_stratified_selector_and_reproduce_script_offline(tmp_path: Path) -> None:
    real_cases = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_text(encoding="utf-8"))
    chosen = select_stratified_cases(real_cases, 12)
    assert len(chosen) == 12
    assert len({c["family_id"] for c in chosen}) == len({c["family_id"] for c in real_cases})

    out_dir = tmp_path / "repro_check"
    manifest = reproduce(
        facts_path=None,
        wide_path=None,
        config_path=ROOT / "configs/llm.phase3.ollama.json",
        methods=("B0",),
        modes=("first_pass",),
        seeds=(11,),
        repair_max_calls=3,
        sample_size=None,
        include_synthetic=False,
        synthetic_only=True,
        out_dir=out_dir,
        overwrite=True,
    )
    assert (out_dir / "eval_summary.json").is_file()
    assert (out_dir / "eval_summary.md").is_file()
    assert (out_dir / "repro_manifest.json").is_file()
    assert "eval_summary.json" in manifest["output_artifacts"]
    assert len(manifest["output_artifacts"]["eval_summary.json"]["sha256"]) == 64
