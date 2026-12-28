"""Kiểm thử đơn vị và xác minh 27/27 kế hoạch vàng (gold plans) cho ``dev-27-v1.1.zip``."""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from fin_assistant.c22 import (
    C22_ALLOWED_METRICS,
    C22_EXTRA_METRICS,
    c22_response_json_schema,
    parse_c22_response,
    run_c22_offline,
    verify_c22_response,
)
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import GoldCase
from fin_assistant.method_c.language import CLanguageError
from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.semantic.store import FactStore, make_companies
from tests.c22.conftest import QDATE

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
from run_phase4_c22_eval import score_phase4_case  # noqa: E402

SNAPSHOT_V2_PATH = ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
DEV27_ZIP_PATH = ROOT / "runs/phase4/tv4-v1/handoff/dev-27-v1.1.zip"
if not DEV27_ZIP_PATH.is_file():
    DEV27_ZIP_PATH = ROOT / "runs/phase4/dev-27-v1.1.zip"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _lk(sid: str, metric: str, ticker: str, period: str, unit: str = "VND") -> dict[str, Any]:
    return {
        "step_id": sid,
        "op": "lookup",
        "metric": metric,
        "tickers": [ticker],
        "period": period,
        "unit": unit,
    }


def _op(sid: str, op: str, left: str, right: str, unit: str | None = None) -> dict[str, Any]:
    row: dict[str, Any] = {
        "step_id": sid,
        "op": op,
        "operands": [left, right],
        "depends_on": [left, right],
    }
    if unit is not None:
        row["unit"] = unit
    return row


def _plan(
    steps: list[dict[str, Any]],
    output_step: str,
    *,
    ticker: str,
    period: str,
    unit: str,
) -> dict[str, Any]:
    return {
        "decomposition": {
            "intent": "derived_metric",
            "tickers": [ticker],
            "periods": [period],
            "ownership_scope": "not_applicable",
            "expected_unit": unit,
            "sub_questions": [s["step_id"] for s in steps],
        },
        "plan": {
            "kind": "plan",
            "steps": steps,
            "output_step": output_step,
            "output_ticker": ticker,
            "output_period": period,
            "output_metric": "formula",
            "output_unit": unit,
        },
    }


def _build_dev27_synthetic_store() -> FactStore:
    rows = [
        ("AAA", 2024, 4, "Q", "BS.EQUITY_TOTAL", "stock", 500e9, "VND", "consolidated", "2025-01-30", 1, "syn:eq"),
        ("AAA", 2024, 4, "Q", "BS.NCI", "stock", 80e9, "VND", "consolidated", "2025-01-30", 1, "syn:nci"),
        ("AAA", 2024, 4, "Q", "BS.EQUITY_PARENT", "stock", 420e9, "VND", "consolidated", "2025-01-30", 1, "syn:ep"),
        ("AAA", 2024, 4, "Q", "BS.TOTAL_ASSETS", "stock", 1000e9, "VND", "consolidated", "2025-01-30", 1, "syn:ta"),
        ("AAA", 2024, 4, "YTD", "IS.NPAT", "flow", 100e9, "VND", "consolidated", "2025-01-30", 1, "syn:npat"),
        ("AAA", 2024, 4, "YTD", "IS.NPAT_PARENT", "flow", 84e9, "VND", "consolidated", "2025-01-30", 1, "syn:np"),
        ("SYN_B", 2024, 4, "Q", "BS.TOTAL_ASSETS", "stock", 2000e9, "VND", "consolidated", "2025-01-30", 1, "syn:b_ta"),
    ]
    cols = [
        "ticker",
        "fiscal_year",
        "fiscal_quarter",
        "period_type",
        "item_code",
        "item_type",
        "value",
        "unit",
        "scope",
        "as_of_date",
        "report_version",
        "source_ref",
    ]
    companies = make_companies([("AAA", "non_financial"), ("SYN_B", "bank")])
    return FactStore(pd.DataFrame(rows, columns=cols), companies)


def test_c22_extra_metrics_and_schema() -> None:
    assert "equity_total" in C22_EXTRA_METRICS
    assert "nci" in C22_EXTRA_METRICS
    schema = c22_response_json_schema()
    step_metric_enum = schema["properties"]["plan"]["properties"]["steps"]["items"]["properties"]["metric"]["enum"]
    plan_metric_enum = schema["properties"]["plan"]["properties"]["metric"]["enum"]
    for extra in ("equity_total", "nci"):
        assert extra in C22_ALLOWED_METRICS
        assert extra in step_metric_enum
        assert extra in plan_metric_enum

    with pytest.raises(CLanguageError):
        parse_c22_response(
            {"plan": {"kind": "plan", "steps": [{"step_id": "Q1", "op": "lookup", "metric": "nci", "tickers": ["AAA"], "period": "9M2024"}], "output_step": "Q1"}}
        )
    with pytest.raises(CLanguageError):
        parse_c22_response(
            {"plan": {"kind": "plan", "steps": [{"step_id": "Q1", "op": "rank", "metric": "equity_total", "universe": "VN30", "order": "desc", "top_n": 3}], "output_step": "Q1"}}
        )
    with pytest.raises(CLanguageError):
        parse_c22_response(
            {"plan": {"kind": "plan", "steps": [{"step_id": "Q1", "op": "lookup", "metric": "equity_total", "tickers": ["AAA"], "period": "2024Q4", "change": "yoy"}], "output_step": "Q1"}}
        )

    s = _build_dev27_synthetic_store()
    # equity_total - nci == equity_parent
    p_eq = _plan(
        [_lk("Q1", "equity_total", "AAA", "FY2024"), _lk("Q2", "nci", "AAA", "FY2024"), _op("Q3", "subtract", "Q1", "Q2", "VND")],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="VND",
    )
    out = run_c22_offline(s, p_eq, question="Vốn chủ cổ đông mẹ của AAA cuối năm 2024?", question_id="T_EQ", question_date=QDATE)
    assert validate_output_contract(out) == []
    assert out.status.value == "ok"
    assert out.value == pytest.approx(420e9)
    assert out.period == "FY2024"
    assert len(out.inputs) == 2

    # Bank direct total_liabilities -> missing_data (NOT not_applicable)
    p_bank = _plan(
        [_lk("Q1", "total_assets", "SYN_B", "FY2024"), _lk("Q2", "total_liabilities", "SYN_B", "FY2024"), _op("Q3", "subtract", "Q1", "Q2", "VND")],
        "Q3",
        ticker="SYN_B",
        period="FY2024",
        unit="VND",
    )
    out_bank = run_c22_offline(s, p_bank, question="Cuối 2024 lấy tài sản SYN_B trừ nợ phải trả?", question_id="T_BANK", question_date=QDATE)
    assert validate_output_contract(out_bank) == []
    assert out_bank.status.value == "missing_data"
    assert any(w.code.value == "missing_input" for w in out_bank.warnings)
    assert out_bank.details["c22_trace"]["first_error_step"] == "Q2"

    # divide(ratio, ratio) -> times
    p_times = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "total_assets", "AAA", "FY2024"),
            _lk("Q3", "npat_parent", "AAA", "FY2024"),
            _lk("Q4", "equity_parent", "AAA", "FY2024"),
            _op("Q5", "divide", "Q1", "Q2", "ratio"),
            _op("Q6", "divide", "Q3", "Q4", "ratio"),
            _op("Q7", "divide", "Q6", "Q5", "times"),
        ],
        "Q7",
        ticker="AAA",
        period="FY2024",
        unit="times",
    )
    out_times = run_c22_offline(s, p_times, question="ROE mẹ gấp mấy lần ROA của AAA năm 2024?", question_id="T_TIMES", question_date=QDATE, verify=True)
    assert validate_output_contract(out_times) == []
    assert out_times.status.value == "ok"
    assert out_times.unit == "times"
    assert out_times.value == pytest.approx((84.0 / 420.0) / (100.0 / 1000.0))

    # Fallback via plan.output_unit == "times"
    p_times_fb = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "total_assets", "AAA", "FY2024"),
            _lk("Q3", "npat_parent", "AAA", "FY2024"),
            _lk("Q4", "equity_parent", "AAA", "FY2024"),
            _op("Q5", "divide", "Q1", "Q2", "ratio"),
            _op("Q6", "divide", "Q3", "Q4", "ratio"),
            _op("Q7", "divide", "Q6", "Q5", "ratio"),
        ],
        "Q7",
        ticker="AAA",
        period="FY2024",
        unit="times",
    )
    out_fb = run_c22_offline(s, p_times_fb, question="ROE mẹ gấp mấy lần ROA của AAA năm 2024?", question_id="T_TIMES_FB", question_date=QDATE, verify=False)
    assert out_fb.unit == "times"


def test_c22_verifier_dev27_rules() -> None:
    known = {"AAA", "SYN_B"}

    # ROE conflict must clarify (D425 / D426 style)
    bad_plan = _plan([_lk("Q1", "roe_ttm", "AAA", "FY2024", "ratio")], "Q1", ticker="AAA", period="FY2024", unit="ratio")
    issues_426 = verify_c22_response(
        "Tôi muốn một số ROE duy nhất của AAA năm 2024 dùng cả LNST mẹ và LNST toàn bộ với vốn bình quân cùng phạm vi.",
        parse_c22_response(bad_plan),
        known_tickers=known,
    )
    assert any(i.code == "ownership_scope_conflict" for i in issues_426)
    from fin_assistant.c22.verifier import SOFT_VERIFIER_CODES

    assert "ownership_scope_conflict" not in SOFT_VERIFIER_CODES

    # Dual-scope ratio (D427 style) must NOT trigger conflict, MUST require unit='times'
    dual_wrong_unit = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "equity_total", "AAA", "FY2024"),
            _lk("Q3", "npat_parent", "AAA", "FY2024"),
            _lk("Q4", "equity_parent", "AAA", "FY2024"),
            _op("Q5", "divide", "Q1", "Q2", "ratio"),
            _op("Q6", "divide", "Q3", "Q4", "ratio"),
            _op("Q7", "divide", "Q5", "Q6", "ratio"),
        ],
        "Q7",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    issues_427_bad = verify_c22_response(
        "Với AAA năm 2024 tôi muốn cả hai phạm vi. ROE toàn bộ gấp bao nhiêu lần ROE mẹ?",
        parse_c22_response(dual_wrong_unit),
        known_tickers=known,
    )
    assert not any(i.code == "ownership_scope_conflict" for i in issues_427_bad)
    assert any(i.code == "unit_mismatch" for i in issues_427_bad)

    dual_ok = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "equity_total", "AAA", "FY2024"),
            _lk("Q3", "npat_parent", "AAA", "FY2024"),
            _lk("Q4", "equity_parent", "AAA", "FY2024"),
            _op("Q5", "divide", "Q1", "Q2", "ratio"),
            _op("Q6", "divide", "Q3", "Q4", "ratio"),
            _op("Q7", "divide", "Q5", "Q6", "times"),
        ],
        "Q7",
        ticker="AAA",
        period="FY2024",
        unit="times",
    )
    assert (
        verify_c22_response(
            "Với AAA năm 2024 tôi muốn cả hai phạm vi. ROE toàn bộ gấp bao nhiêu lần ROE mẹ?",
            parse_c22_response(dual_ok),
            known_tickers=known,
        )
        == []
    )

    # D421-style "từ đầu đến cuối năm" allows year - 1
    p_421 = _plan(
        [
            _lk("Q1", "nci", "AAA", "FY2023"),
            _lk("Q2", "nci", "AAA", "FY2022"),
            _op("Q3", "subtract", "Q1", "Q2", "VND"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2023",
        unit="VND",
    )
    assert (
        verify_c22_response(
            "Với AAA năm 2023 hãy lấy biến động lợi ích không kiểm soát từ đầu đến cuối năm.",
            parse_c22_response(p_421),
            known_tickers=known,
        )
        == []
    )

    # D417-style acceleration allows min_year - 2
    p_417 = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2025"),
            _lk("Q2", "npat", "AAA", "FY2024"),
            _lk("Q3", "npat", "AAA", "FY2023"),
            _op("Q4", "pct_change", "Q1", "Q2", "ratio"),
            _op("Q5", "pct_change", "Q2", "Q3", "ratio"),
            _op("Q6", "diff_pp", "Q4", "Q5", "pp"),
        ],
        "Q6",
        ticker="AAA",
        period="FY2025",
        unit="pp",
    )
    assert (
        verify_c22_response(
            "Tăng trưởng LNST hợp nhất AAA năm 2025 cao hơn mức tăng trưởng năm 2024 bao nhiêu điểm phần trăm? Mỗi năm so với năm liền trước.",
            parse_c22_response(p_417),
            known_tickers=known,
        )
        == []
    )

    # Orphan / unused steps and expected_unit='ratio' vs VND output detection (v0.3)
    orphan_plan = _plan(
        [
            _lk("Q1", "npat_parent", "AAA", "FY2024", "VND"),
            _lk("Q2", "npat_parent", "AAA", "FY2023", "VND"),
        ],
        "Q1",
        ticker="AAA",
        period="FY2024",
        unit="VND",
    )
    orphan_plan["decomposition"]["expected_unit"] = "ratio"
    issues_orphan = verify_c22_response(
        "Tốc độ tăng LNST mẹ AAA năm 2024 so với 2023 theo tỷ lệ?",
        parse_c22_response(orphan_plan),
        known_tickers=known,
    )
    orphan_codes = {i.code for i in issues_orphan}
    assert "unused_steps" in orphan_codes
    assert "unit_mismatch" in orphan_codes

    # v0.4: multi-step YYYY-12-31 -> FY<YYYY> normalization (only when no explicit date/quarter cue)
    s_norm = _build_dev27_synthetic_store()
    p_ye = _plan(
        [_lk("Q1", "equity_total", "AAA", "2024-12-31"), _lk("Q2", "nci", "AAA", "2024-12-31"), _op("Q3", "subtract", "Q1", "Q2", "VND")],
        "Q3",
        ticker="AAA",
        period="2024-12-31",
        unit="VND",
    )
    out_fy = run_c22_offline(s_norm, p_ye, question="Cuối 2024 vốn chủ AAA trừ CĐKKS là bao nhiêu?", question_id="T_YE_FY", question_date=QDATE)
    assert out_fy.period == "FY2024"
    out_date = run_c22_offline(s_norm, p_ye, question="Ngày 31/12/2024 vốn chủ AAA trừ CĐKKS là bao nhiêu?", question_id="T_YE_DATE", question_date=QDATE)
    assert out_date.period == "2024-12-31"
    p_single_ye = _plan([_lk("Q1", "equity_total", "AAA", "2024-12-31")], "Q1", ticker="AAA", period="2024-12-31", unit="VND")
    out_single_ye = run_c22_offline(s_norm, p_single_ye, question="Vốn chủ AAA năm 2024?", question_id="T_SINGLE_YE", question_date=QDATE)
    assert out_single_ye.period == "2024-12-31"

    # v0.4: duplicate_operands, missing_avg_step (with 'thay vì bình quân' bypass), and nci metric_confusion
    dup_avg = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "total_assets", "AAA", "2024-12-31"),
            _op("Q3", "add", "Q2", "Q2", "VND"),
            _op("Q4", "divide", "Q1", "Q3", "ratio"),
        ],
        "Q4",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    dup_codes = {i.code for i in verify_c22_response("ROA năm 2024 của AAA tính theo tài sản bình quân đầu và cuối năm?", parse_c22_response(dup_avg), known_tickers=known)}
    assert {"duplicate_operands", "missing_avg_step"}.issubset(dup_codes)

    no_avg_ok = _plan(
        [_lk("Q1", "npat", "AAA", "FY2024"), _lk("Q2", "total_assets", "AAA", "2024-12-31"), _op("Q3", "divide", "Q1", "Q2", "ratio")],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    assert not any(
        i.code == "missing_avg_step"
        for i in verify_c22_response("ROA năm 2024 của AAA dùng số dư cuối năm thay vì bình quân?", parse_c22_response(no_avg_ok), known_tickers=known)
    )

    nci_bad = _plan([_lk("Q1", "nci", "AAA", "FY2024")], "Q1", ticker="AAA", period="FY2024", unit="VND")
    nci_codes = {i.code for i in verify_c22_response("LNST năm 2024 của AAA thuộc cổ đông không kiểm soát là bao nhiêu VND?", parse_c22_response(nci_bad), known_tickers=known)}
    assert "metric_confusion" in nci_codes

    # v0.6: prompt, actionable errors, verifier guards, canonical metric inference, surgical repair
    from fin_assistant.c22 import MethodC22
    from fin_assistant.c22.prompt import C22_PROMPT_VERSION, C22_SYSTEM_PROMPT
    from fin_assistant.pipelines.config import LLMConfig
    from fin_assistant.pipelines.llm_client import MockLLMClient

    assert C22_PROMPT_VERSION == "c22-prompt-0.8"
    assert "VND / VND" in C22_SYSTEM_PROMPT
    assert "bằng bao nhiêu lần" in C22_SYSTEM_PROMPT
    assert 'output_unit="times"' in C22_SYSTEM_PROMPT

    # Reserved step_id rejected
    with pytest.raises(CLanguageError, match="không được đặt là"):
        parse_c22_response(
            {"plan": {"kind": "plan", "steps": [_lk("output_step", "equity_total", "AAA", "FY2024")], "output_step": "output_step"}}
        )

    # Canonicalize unambiguous hybrid year-end aliases (FY2025-12-31, FY2024Q4 -> FY2025, FY2024)
    p_hyb_extra = parse_c22_response(
        {"plan": {"kind": "plan", "steps": [_lk("Q1", "equity_total", "AAA", "FY2025-12-31")], "output_step": "Q1", "output_period": "FY2025-12-31"}}
    )
    assert p_hyb_extra.plan.steps[0].period == "FY2025"
    assert p_hyb_extra.plan.output_period == "FY2025"
    p_hyb_std = parse_c22_response(
        {"plan": {"kind": "plan", "steps": [_lk("Q1", "total_assets", "AAA", "FY2024Q4")], "output_step": "Q1", "output_period": "FY2024Q4"}}
    )
    assert p_hyb_std.plan.steps[0].period == "FY2024"
    assert p_hyb_std.plan.output_period == "FY2024"
    for bad_per in ("FY25", "FY2024-12", "FY2024Q2", "2024-11-29"):
        with pytest.raises(CLanguageError) as exc_info:
            parse_c22_response(
                {"plan": {"kind": "plan", "steps": [_lk("Q1", "equity_total", "AAA", bad_per)], "output_step": "Q1"}}
            )
        assert exc_info.value.category == "period_outside_language"

    # equity_parent / equity_total on pure-profit question triggers metric_confusion
    eq_profit_bad = _plan(
        [_lk("Q1", "npat", "AAA", "FY2024"), _lk("Q2", "equity_parent", "AAA", "2024-12-31"), _op("Q3", "divide", "Q1", "Q2", "ratio")],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    assert "metric_confusion" in {
        i.code for i in verify_c22_response("Bao nhiêu phần LNST hợp nhất AAA năm 2024 thuộc cổ đông mẹ? Trả tỷ lệ.", parse_c22_response(eq_profit_bad), known_tickers=known)
    }
    assert not any(
        i.code == "metric_confusion"
        for i in verify_c22_response("ROE cổ đông mẹ AAA năm 2024 trên vốn mẹ là bao nhiêu?", parse_c22_response(eq_profit_bad), known_tickers=known)
    )

    # table_operand_not_allowed
    rank_op_plan = _plan(
        [
            {"step_id": "Q1", "op": "rank", "metric": "npat", "universe": "vn30", "period": "FY2024", "order": "desc", "top_n": 3},
            _lk("Q2", "npat", "AAA", "FY2024"),
            _op("Q3", "subtract", "Q1", "Q2", "VND"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="VND",
    )
    tbl_codes = {i.code for i in verify_c22_response("So sánh top 3 LNST với AAA năm 2024?", parse_c22_response(rank_op_plan), known_tickers=known)}
    assert "table_operand_not_allowed" in tbl_codes

    # Double subtraction equity_parent - nci
    dbl_sub = _plan(
        [_lk("Q1", "equity_parent", "AAA", "FY2024"), _lk("Q2", "nci", "AAA", "FY2024"), _op("Q3", "subtract", "Q1", "Q2", "VND")],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="VND",
    )
    dbl_codes = {i.code for i in verify_c22_response("Vốn chủ cổ đông mẹ của AAA cuối năm 2024?", parse_c22_response(dbl_sub), known_tickers=known)}
    assert "metric_confusion" in dbl_codes

    # roe_ttm on "ROE toàn bộ" & "thay vì bình quân"
    roe_total_bad = _plan([_lk("Q1", "roe_ttm", "AAA", "TTM@2024-12-31", "ratio")], "Q1", ticker="AAA", period="FY2024", unit="ratio")
    assert "metric_confusion" in {i.code for i in verify_c22_response("ROE toàn bộ của AAA năm 2024 là bao nhiêu?", parse_c22_response(roe_total_bad), known_tickers=known)}
    assert "metric_confusion" in {i.code for i in verify_c22_response("ROE năm 2024 của AAA dùng vốn cuối năm thay vì bình quân?", parse_c22_response(roe_total_bad), known_tickers=known)}

    # npat_parent on "LNST toàn bộ"
    npat_bad = _plan([_lk("Q1", "npat_parent", "AAA", "FY2024")], "Q1", ticker="AAA", period="FY2024", unit="VND")
    assert "metric_confusion" in {i.code for i in verify_c22_response("LNST toàn bộ năm 2024 của AAA?", parse_c22_response(npat_bad), known_tickers=known)}

    # LNST of NCI without subtract(npat, npat_parent)
    nci_missing_sub = _plan([_lk("Q1", "npat", "AAA", "FY2024")], "Q1", ticker="AAA", period="FY2024", unit="VND")
    assert "metric_confusion" in {i.code for i in verify_c22_response("LNST năm 2024 của AAA thuộc cổ đông không kiểm soát?", parse_c22_response(nci_missing_sub), known_tickers=known)}

    # Canonical metric inference
    s_cat = _build_dev27_synthetic_store()
    s_cat_df = pd.DataFrame(
        [
            ("AAA", 2024, 4, "Q", "BS.EQUITY_TOTAL", "stock", 500e9, "VND", "consolidated", "2025-01-30", 1, "syn:eq"),
            ("AAA", 2024, 4, "Q", "BS.TOTAL_LIABILITIES", "stock", 300e9, "VND", "consolidated", "2025-01-30", 1, "syn:tl"),
            ("AAA", 2024, 4, "YTD", "IS.NET_REVENUE", "flow", 1000e9, "VND", "consolidated", "2025-01-30", 1, "syn:rev"),
            ("AAA", 2024, 4, "YTD", "IS.GROSS_PROFIT", "flow", 400e9, "VND", "consolidated", "2025-01-30", 1, "syn:gp"),
            ("AAA", 2024, 4, "YTD", "IS.NPAT", "flow", 100e9, "VND", "consolidated", "2025-01-30", 1, "syn:np"),
        ],
        columns=["ticker", "fiscal_year", "fiscal_quarter", "period_type", "item_code", "item_type", "value", "unit", "scope", "as_of_date", "report_version", "source_ref"],
    )
    st_cat = FactStore(s_cat_df, make_companies([("AAA", "non_financial")]))
    lev_plan = _plan([_lk("Q1", "total_liabilities", "AAA", "2024-12-31"), _lk("Q2", "equity_total", "AAA", "2024-12-31"), _op("Q3", "divide", "Q1", "Q2", "times")], "Q3", ticker="AAA", period="2024-12-31", unit="times")
    assert run_c22_offline(st_cat, lev_plan, question="Nợ trên vốn AAA bằng bao nhiêu lần?", question_id="M1", question_date=QDATE).metric == "liabilities_to_equity"
    gm_plan = _plan([_lk("Q1", "gross_profit", "AAA", "FY2024"), _lk("Q2", "net_revenue", "AAA", "FY2024"), _op("Q3", "divide", "Q1", "Q2", "ratio")], "Q3", ticker="AAA", period="FY2024", unit="ratio")
    assert run_c22_offline(st_cat, gm_plan, question="Biên gộp AAA 2024?", question_id="M2", question_date=QDATE).metric == "gross_margin"
    nm_plan = _plan([_lk("Q1", "npat", "AAA", "FY2024"), _lk("Q2", "net_revenue", "AAA", "FY2024"), _op("Q3", "divide", "Q1", "Q2", "ratio")], "Q3", ticker="AAA", period="FY2024", unit="ratio")
    assert run_c22_offline(st_cat, nm_plan, question="Biên ròng AAA 2024?", question_id="M3", question_date=QDATE).metric == "net_margin"
    comp_plan = _plan([_lk("Q1", "net_revenue", "AAA", "FY2024"), _lk("Q2", "gross_profit", "AAA", "FY2024"), _op("Q3", "subtract", "Q1", "Q2", "VND"), _op("Q4", "divide", "Q2", "Q3", "ratio")], "Q4", ticker="AAA", period="FY2024", unit="ratio")
    assert run_c22_offline(st_cat, comp_plan, question="Lãi gộp trên giá vốn AAA 2024?", question_id="M4", question_date=QDATE).metric == "formula"

    # Surgical repair prompt includes previous JSON for semantic errors, fresh repair for structural/repeating errors
    seen_prompts: list[str] = []
    good_eq = _plan([_lk("Q1", "equity_total", "AAA", "FY2024"), _lk("Q2", "nci", "AAA", "FY2024"), _op("Q3", "subtract", "Q1", "Q2", "VND")], "Q3", ticker="AAA", period="FY2024", unit="VND")

    def _responder(_sys: str, user_p: str, _cfg: LLMConfig) -> str:
        seen_prompts.append(user_p)
        if len(seen_prompts) == 1:
            return json.dumps(dbl_sub, ensure_ascii=False)
        return json.dumps(good_eq, ensure_ascii=False)

    pipe = MethodC22(LLMConfig(model="mock-3b", max_repair_calls=2), MockLLMClient(responder=_responder), s_cat)
    res_rep = pipe.run_question("REP_V06", "Vốn chủ cổ đông mẹ của AAA cuối năm 2024?", question_date=QDATE)
    assert res_rep.is_valid
    assert "[JSON LƯỢT TRƯỚC CỦA BẠN]:" in seen_prompts[1]
    assert "equity_parent" in seen_prompts[1]

    struct_prompts: list[str] = []
    bad_struct = {"plan": {"kind": "plan", "steps": [_lk("Q1", "equity_total", "AAA", "FY2024")], "output_step": "Q3"}}

    def _struct_responder(_sys: str, user_p: str, _cfg: LLMConfig) -> str:
        struct_prompts.append(user_p)
        if len(struct_prompts) == 1:
            return json.dumps(bad_struct, ensure_ascii=False)
        return json.dumps(good_eq, ensure_ascii=False)

    pipe_s = MethodC22(LLMConfig(model="mock-3b", max_repair_calls=2), MockLLMClient(responder=_struct_responder), s_cat)
    res_s = pipe_s.run_question("REP_FRESH", "Vốn chủ cổ đông mẹ của AAA cuối năm 2024?", question_date=QDATE)
    assert res_s.is_valid
    assert "[JSON LƯỢT TRƯỚC CỦA BẠN]:" not in struct_prompts[1]
    assert "KHÔNG chép lại JSON lỗi cũ" in struct_prompts[1]

    repeat_prompts: list[str] = []

    def _repeat_responder(_sys: str, user_p: str, _cfg: LLMConfig) -> str:
        repeat_prompts.append(user_p)
        if len(repeat_prompts) <= 2:
            return json.dumps(dbl_sub, ensure_ascii=False)
        return json.dumps(good_eq, ensure_ascii=False)

    pipe_r = MethodC22(LLMConfig(model="mock-3b", max_repair_calls=2), MockLLMClient(responder=_repeat_responder), s_cat)
    res_r = pipe_r.run_question("REP_LOOP", "Vốn chủ cổ đông mẹ của AAA cuối năm 2024?", question_date=QDATE)
    assert res_r.is_valid
    assert "[JSON LƯỢT TRƯỚC CỦA BẠN]:" in repeat_prompts[1]
    assert "[JSON LƯỢT TRƯỚC CỦA BẠN]:" not in repeat_prompts[2]
    assert "lặp lại lỗi cũ" in repeat_prompts[2]

    # v0.8: soft verifier remind-once acceptance, failed attempts persistence, ROE pair inversion
    # Soft verifier issue (e.g. missing_avg_step) reminds once, then accepts on repeated attempt with flag
    soft_bad = _plan(
        [_lk("Q1", "npat", "AAA", "FY2024"), _lk("Q2", "total_assets", "AAA", "2024-12-31"), _op("Q3", "divide", "Q1", "Q2", "ratio")],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    soft_calls = 0

    def _soft_responder(_sys: str, _user_p: str, _cfg: LLMConfig) -> str:
        nonlocal soft_calls
        soft_calls += 1
        return json.dumps(soft_bad, ensure_ascii=False)

    pipe_soft = MethodC22(LLMConfig(model="mock-7b", max_repair_calls=2), MockLLMClient(responder=_soft_responder), s_cat)
    res_soft = pipe_soft.run_question(
        "SOFT_ONCE",
        "ROA năm 2024 của AAA tính theo tài sản bình quân đầu và cuối năm?",
        question_date=QDATE,
    )
    assert soft_calls == 2
    assert res_soft.is_valid
    assert res_soft.output is not None
    assert any(w["code"] == "missing_avg_step" for w in res_soft.output.details["soft_warnings_accepted"])
    assert any(a["stage"] == "verifier_soft_accepted" for a in res_soft.output.details["c_attempts"])

    # Hard verifier issue still blocks through all attempts AND persists attempts on failure
    hard_calls = 0

    def _hard_responder(_sys: str, _user_p: str, _cfg: LLMConfig) -> str:
        nonlocal hard_calls
        hard_calls += 1
        return json.dumps(dbl_sub, ensure_ascii=False)

    pipe_hard = MethodC22(LLMConfig(model="mock-7b", max_repair_calls=2), MockLLMClient(responder=_hard_responder), s_cat)
    res_hard = pipe_hard.run_question(
        "HARD_FAIL",
        "Vốn chủ cổ đông mẹ của AAA cuối năm 2024?",
        question_date=QDATE,
    )
    assert hard_calls == 3
    assert not res_hard.is_valid
    assert len(res_hard.attempts) == 3
    assert all(a["stage"] == "verifier" for a in res_hard.attempts)

    # D427-style ROE comparison inversion (including "nếu coi ROE mẹ là một lần thì ROE toàn bộ...")
    roe_inv = _plan(
        [
            _lk("Q1", "roe_ttm", "AAA", "FY2024", "ratio"),
            _lk("Q2", "roe_total", "AAA", "FY2024", "ratio"),
            _op("Q3", "divide", "Q1", "Q2", "times"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="times",
    )
    roe_inv_issues = verify_c22_response(
        "ROE toàn bộ của AAA năm 2024 cao gấp mấy lần ROE cổ đông mẹ?",
        parse_c22_response(roe_inv),
        known_tickers=known,
    )
    assert not any(i.code == "ownership_scope_conflict" for i in roe_inv_issues)
    assert any(i.code == "roe_scope_order_mismatch" and "['Q2', 'Q1']" in i.message for i in roe_inv_issues)
    roe_base_one_ok = _plan(
        [
            _lk("Q1", "roe_total", "AAA", "FY2024", "ratio"),
            _lk("Q2", "roe_ttm", "AAA", "FY2024", "ratio"),
            _op("Q3", "divide", "Q1", "Q2", "times"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="times",
    )
    assert verify_c22_response(
        "Ở AAA năm 2024, nếu coi ROE mẹ là một lần thì ROE toàn tập đoàn tương ứng bao nhiêu lần?",
        parse_c22_response(roe_base_one_ok),
        known_tickers=known,
    ) == []
    assert any(
        i.code == "roe_scope_order_mismatch"
        for i in verify_c22_response(
            "Ở AAA năm 2024, nếu coi ROE mẹ là một lần thì ROE toàn tập đoàn tương ứng bao nhiêu lần?",
            parse_c22_response(roe_inv),
            known_tickers=known,
        )
    )
    # D421-style reconciliation using BS.NCI alongside npat - npat_parent must NOT trigger metric_confusion
    d421_ok = _plan(
        [
            _lk("N0", "nci", "AAA", "FY2023"),
            _lk("N1", "nci", "AAA", "FY2022"),
            _lk("T0", "npat", "AAA", "FY2023"),
            _lk("P0", "npat_parent", "AAA", "FY2023"),
            _op("DN", "subtract", "N0", "N1", "VND"),
            _op("NC0", "subtract", "T0", "P0", "VND"),
            _op("R", "subtract", "DN", "NC0", "VND"),
        ],
        "R",
        ticker="AAA",
        period="FY2023",
        unit="VND",
    )
    assert verify_c22_response(
        "Tại AAA, lợi ích cổ đông không kiểm soát cuối năm 2023 trừ số đầu năm và trừ tiếp lợi nhuận sau thuế năm 2023 thuộc nhóm này còn bao nhiêu đồng?",
        parse_c22_response(d421_ok),
        known_tickers=known,
    ) == []

    # Prompt v0.8 includes 7-step example and bank ratio example with no real VN30 tickers
    from fin_assistant.c22.prompt import _EXAMPLES as V08_EXAMPLES

    assert max(len(ans["plan"].get("steps", [])) for _, ans in V08_EXAMPLES) >= 7
    assert verify_c22_response(V08_EXAMPLES[2][0], parse_c22_response(V08_EXAMPLES[2][1]), known_tickers={"SYN_X"}) == []
    assert verify_c22_response(V08_EXAMPLES[3][0], parse_c22_response(V08_EXAMPLES[3][1]), known_tickers={"SYN_B"}) == []

    # v0.7.1: asks_vnd, whole-over-part inversion, step-targeted double subtraction, missing_mentioned_year
    vnd_bad = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "npat_parent", "AAA", "FY2024"),
            _op("Q3", "subtract", "Q1", "Q2", "VND"),
            _op("Q4", "divide", "Q3", "Q2", "ratio"),
        ],
        "Q4",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    vnd_issues = verify_c22_response(
        "LNST năm 2024 của AAA thuộc cổ đông không kiểm soát là bao nhiêu VND?",
        parse_c22_response(vnd_bad),
        known_tickers=known,
    )
    assert any(i.code == "unit_mismatch" and i.step_id == "Q4" for i in vnd_issues)

    dev38_roe_plan = _plan(
        [_lk("Q1", "roe_ttm", "AAA", "FY2024", "ratio")],
        "Q1",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    dev38_roe_issues = verify_c22_response(
        "ROE cổ đông mẹ AAA năm 2024 bằng bao nhiêu? tiền trả VND, tỷ lệ trả ratio.",
        parse_c22_response(dev38_roe_plan),
        known_tickers=known,
    )
    assert not any(i.code == "unit_mismatch" for i in dev38_roe_issues)

    inv_mix = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "npat_parent", "AAA", "FY2024"),
            _op("Q3", "divide", "Q1", "Q2", "ratio"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    inv_issues = verify_c22_response(
        "Bao nhiêu phần LNST hợp nhất AAA năm 2024 thuộc cổ đông mẹ? Trả tỷ lệ.",
        parse_c22_response(inv_mix),
        known_tickers=known,
    )
    assert any(
        i.code == "division_direction_mismatch" and "['Q2', 'Q1']" in i.message
        for i in inv_issues
    )
    ok_mix = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2024"),
            _lk("Q2", "npat_parent", "AAA", "FY2024"),
            _op("Q3", "divide", "Q2", "Q1", "ratio"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2024",
        unit="ratio",
    )
    assert (
        verify_c22_response(
            "Bao nhiêu phần LNST hợp nhất AAA năm 2024 thuộc cổ đông mẹ? Trả tỷ lệ.",
            parse_c22_response(ok_mix),
            known_tickers=known,
        )
        == []
    )

    dbl_issues = verify_c22_response(
        "Vốn chủ cổ đông mẹ của AAA cuối năm 2024?",
        parse_c22_response(dbl_sub),
        known_tickers=known,
    )
    assert any(
        i.code == "metric_confusion"
        and i.step_id == "Q1"
        and "equity_total" in i.message
        and "HOẶC" not in i.message
        for i in dbl_issues
    )

    yr_missing = _plan(
        [_lk("Q1", "npat", "AAA", "FY2025")],
        "Q1",
        ticker="AAA",
        period="FY2025",
        unit="VND",
    )
    assert any(
        i.code == "missing_mentioned_year"
        for i in verify_c22_response(
            "Biến động LNST hợp nhất AAA năm 2025 so với 2024?",
            parse_c22_response(yr_missing),
            known_tickers=known,
        )
    )
    yr_both = _plan(
        [
            _lk("Q1", "npat", "AAA", "FY2025"),
            _lk("Q2", "npat", "AAA", "FY2024"),
            _op("Q3", "subtract", "Q1", "Q2", "VND"),
        ],
        "Q3",
        ticker="AAA",
        period="FY2025",
        unit="VND",
    )
    assert (
        verify_c22_response(
            "Biến động LNST hợp nhất AAA năm 2025 so với 2024?",
            parse_c22_response(yr_both),
            known_tickers=known,
        )
        == []
    )
    yr_yoy = _plan(
        [
            {
                "step_id": "Q1",
                "op": "lookup",
                "metric": "npat",
                "tickers": ["AAA"],
                "period": "FY2025",
                "change": "yoy",
                "change_unit": "vnd",
                "unit": "VND",
            }
        ],
        "Q1",
        ticker="AAA",
        period="FY2025",
        unit="VND",
    )
    assert (
        verify_c22_response(
            "Biến động LNST hợp nhất AAA năm 2025 so với 2024?",
            parse_c22_response(yr_yoy),
            known_tickers=known,
        )
        == []
    )


def _gold_plan_for_case(qid: str, ticker: str, period: str) -> dict[str, Any]:
    y0 = int(period[2:])
    p0, p1, p2 = f"FY{y0}", f"FY{y0 - 1}", f"FY{y0 - 2}"

    if qid == "D401":  # E0-N0
        return _plan([_lk("E0", "equity_total", ticker, p0), _lk("N0", "nci", ticker, p0), _op("R", "subtract", "E0", "N0", "VND")], "R", ticker=ticker, period=p0, unit="VND")
    if qid == "D402":  # (E0-N0)/(E1-N1)-1
        return _plan(
            [
                _lk("E0", "equity_total", ticker, p0),
                _lk("N0", "nci", ticker, p0),
                _lk("E1", "equity_total", ticker, p1),
                _lk("N1", "nci", ticker, p1),
                _op("P0", "subtract", "E0", "N0", "VND"),
                _op("P1", "subtract", "E1", "N1", "VND"),
                _op("R", "pct_change", "P0", "P1", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D403":  # (E0-N0)/E0-(E1-N1)/E1
        return _plan(
            [
                _lk("E0", "equity_total", ticker, p0),
                _lk("N0", "nci", ticker, p0),
                _lk("E1", "equity_total", ticker, p1),
                _lk("N1", "nci", ticker, p1),
                _op("P0", "subtract", "E0", "N0", "VND"),
                _op("P1", "subtract", "E1", "N1", "VND"),
                _op("S0", "divide", "P0", "E0", "ratio"),
                _op("S1", "divide", "P1", "E1", "ratio"),
                _op("R", "diff_pp", "S0", "S1", "pp"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="pp",
        )
    if qid == "D404":  # P0/T0
        return _plan([_lk("P0", "npat_parent", ticker, p0), _lk("T0", "npat", ticker, p0), _op("R", "divide", "P0", "T0", "ratio")], "R", ticker=ticker, period=p0, unit="ratio")
    if qid == "D405":  # (P0+P1)/(T0+T1)
        return _plan(
            [
                _lk("P0", "npat_parent", ticker, p0),
                _lk("P1", "npat_parent", ticker, p1),
                _lk("T0", "npat", ticker, p0),
                _lk("T1", "npat", ticker, p1),
                _op("SP", "add", "P0", "P1", "VND"),
                _op("ST", "add", "T0", "T1", "VND"),
                _op("R", "divide", "SP", "ST", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D406":  # (T0-P0)/T0
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("P0", "npat_parent", ticker, p0),
                _op("NC0", "subtract", "T0", "P0", "VND"),
                _op("R", "divide", "NC0", "T0", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid in ("D407", "D409"):  # A0-L0
        return _plan([_lk("A0", "total_assets", ticker, p0), _lk("L0", "total_liabilities", ticker, p0), _op("R", "subtract", "A0", "L0", "VND")], "R", ticker=ticker, period=p0, unit="VND")
    if qid == "D408":  # (A0-A1)-(L0-L1)
        return _plan(
            [
                _lk("A0", "total_assets", ticker, p0),
                _lk("A1", "total_assets", ticker, p1),
                _lk("L0", "total_liabilities", ticker, p0),
                _lk("L1", "total_liabilities", ticker, p1),
                _op("DA", "subtract", "A0", "A1", "VND"),
                _op("DL", "subtract", "L0", "L1", "VND"),
                _op("R", "subtract", "DA", "DL", "VND"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="VND",
        )
    if qid == "D410":  # T0-P0
        return _plan([_lk("T0", "npat", ticker, p0), _lk("P0", "npat_parent", ticker, p0), _op("R", "subtract", "T0", "P0", "VND")], "R", ticker=ticker, period=p0, unit="VND")
    if qid == "D411":  # ((T0-P0)-(T1-P1))/(T0-T1)
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("P0", "npat_parent", ticker, p0),
                _lk("T1", "npat", ticker, p1),
                _lk("P1", "npat_parent", ticker, p1),
                _op("NC0", "subtract", "T0", "P0", "VND"),
                _op("NC1", "subtract", "T1", "P1", "VND"),
                _op("DNC", "subtract", "NC0", "NC1", "VND"),
                _op("DT", "subtract", "T0", "T1", "VND"),
                _op("R", "divide", "DNC", "DT", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D412":  # (T0-P0)+(T1-P1)
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("P0", "npat_parent", ticker, p0),
                _lk("T1", "npat", ticker, p1),
                _lk("P1", "npat_parent", ticker, p1),
                _op("NC0", "subtract", "T0", "P0", "VND"),
                _op("NC1", "subtract", "T1", "P1", "VND"),
                _op("R", "add", "NC0", "NC1", "VND"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="VND",
        )
    if qid == "D413":  # T0/((A0+A1)/2)
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("A0", "total_assets", ticker, p0),
                _lk("A1", "total_assets", ticker, p1),
                _op("AAVG", "avg", "A0", "A1", "VND"),
                _op("R", "divide", "T0", "AAVG", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D414":  # T0/((E0+E1)/2)-T0/((A0+A1)/2)
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("E0", "equity_total", ticker, p0),
                _lk("E1", "equity_total", ticker, p1),
                _lk("A0", "total_assets", ticker, p0),
                _lk("A1", "total_assets", ticker, p1),
                _op("EAVG", "avg", "E0", "E1", "VND"),
                _op("AAVG", "avg", "A0", "A1", "VND"),
                _op("ROE", "divide", "T0", "EAVG", "ratio"),
                _op("ROA", "divide", "T0", "AAVG", "ratio"),
                _op("R", "diff_pp", "ROE", "ROA", "pp"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="pp",
        )
    if qid == "D415":  # (P0/(E0-N0))/(T0/A0)
        return _plan(
            [
                _lk("P0", "npat_parent", ticker, p0),
                _lk("E0", "equity_total", ticker, p0),
                _lk("N0", "nci", ticker, p0),
                _lk("T0", "npat", ticker, p0),
                _lk("A0", "total_assets", ticker, p0),
                _op("EP0", "subtract", "E0", "N0", "VND"),
                _op("ROEP", "divide", "P0", "EP0", "ratio"),
                _op("ROA", "divide", "T0", "A0", "ratio"),
                _op("R", "divide", "ROEP", "ROA", "times"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="times",
        )
    if qid == "D416":  # P0/P1-1
        return _plan(
            [_lk("P0", "npat_parent", ticker, p0), _lk("P1", "npat_parent", ticker, p1), _op("R", "pct_change", "P0", "P1", "ratio")],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D417":  # T0/T1-T1/T2
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("T1", "npat", ticker, p1),
                _lk("T2", "npat", ticker, p2),
                _op("G0", "pct_change", "T0", "T1", "ratio"),
                _op("G1", "pct_change", "T1", "T2", "ratio"),
                _op("R", "diff_pp", "G0", "G1", "pp"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="pp",
        )
    if qid == "D418":  # P0/P1-T0/T1
        return _plan(
            [
                _lk("P0", "npat_parent", ticker, p0),
                _lk("P1", "npat_parent", ticker, p1),
                _lk("T0", "npat", ticker, p0),
                _lk("T1", "npat", ticker, p1),
                _op("GP", "pct_change", "P0", "P1", "ratio"),
                _op("GT", "pct_change", "T0", "T1", "ratio"),
                _op("R", "diff_pp", "GP", "GT", "pp"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="pp",
        )
    if qid == "D419":  # E0-T0
        return _plan([_lk("E0", "equity_total", ticker, p0), _lk("T0", "npat", ticker, p0), _op("R", "subtract", "E0", "T0", "VND")], "R", ticker=ticker, period=p0, unit="VND")
    if qid == "D420":  # E0-E1-T0
        return _plan(
            [
                _lk("E0", "equity_total", ticker, p0),
                _lk("E1", "equity_total", ticker, p1),
                _lk("T0", "npat", ticker, p0),
                _op("DE", "subtract", "E0", "E1", "VND"),
                _op("R", "subtract", "DE", "T0", "VND"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="VND",
        )
    if qid == "D421":  # N0-N1-(T0-P0)
        return _plan(
            [
                _lk("N0", "nci", ticker, p0),
                _lk("N1", "nci", ticker, p1),
                _lk("T0", "npat", ticker, p0),
                _lk("P0", "npat_parent", ticker, p0),
                _op("DN", "subtract", "N0", "N1", "VND"),
                _op("NC0", "subtract", "T0", "P0", "VND"),
                _op("R", "subtract", "DN", "NC0", "VND"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="VND",
        )
    if qid == "D422":  # L0/A0
        return _plan([_lk("L0", "total_liabilities", ticker, p0), _lk("A0", "total_assets", ticker, p0), _op("R", "divide", "L0", "A0", "ratio")], "R", ticker=ticker, period=p0, unit="ratio")
    if qid == "D423":  # (L0-L1)/(A0-A1)
        return _plan(
            [
                _lk("L0", "total_liabilities", ticker, p0),
                _lk("L1", "total_liabilities", ticker, p1),
                _lk("A0", "total_assets", ticker, p0),
                _lk("A1", "total_assets", ticker, p1),
                _op("DL", "subtract", "L0", "L1", "VND"),
                _op("DA", "subtract", "A0", "A1", "VND"),
                _op("R", "divide", "DL", "DA", "ratio"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid == "D424":  # (L0-L1)/L1
        return _plan(
            [_lk("L0", "total_liabilities", ticker, p0), _lk("L1", "total_liabilities", ticker, p1), _op("R", "pct_change", "L0", "L1", "ratio")],
            "R",
            ticker=ticker,
            period=p0,
            unit="ratio",
        )
    if qid in ("D425", "D426"):  # clarify ROE ownership scope
        return {
            "decomposition": {
                "intent": "clarify",
                "tickers": [ticker],
                "periods": [p0],
                "ownership_scope": "ambiguous",
                "expected_unit": "ratio",
                "sub_questions": ["Xác định cơ sở ROE cổ đông mẹ hay toàn tập đoàn"],
                "ambiguity_reason": "Chưa xác định phạm vi sở hữu ROE.",
                "clarify_candidates": ["roe_ttm", "roe_total"],
            },
            "plan": {
                "kind": "clarify",
                "metric": "roe_ttm",
                "tickers": [ticker],
                "period": p0,
                "candidates": ["roe_ttm", "roe_total"],
                "reason": "Bạn muốn tính ROE theo cổ đông công ty mẹ (roe_ttm) hay toàn tập đoàn (roe_total)?",
            },
        }
    if qid == "D427":  # (T0/((E0+E1)/2))/(P0/((E0-N0+E1-N1)/2))
        return _plan(
            [
                _lk("T0", "npat", ticker, p0),
                _lk("P0", "npat_parent", ticker, p0),
                _lk("E0", "equity_total", ticker, p0),
                _lk("E1", "equity_total", ticker, p1),
                _lk("N0", "nci", ticker, p0),
                _lk("N1", "nci", ticker, p1),
                _op("EP0", "subtract", "E0", "N0", "VND"),
                _op("EP1", "subtract", "E1", "N1", "VND"),
                _op("EAVG", "avg", "E0", "E1", "VND"),
                _op("EPAVG", "avg", "EP0", "EP1", "VND"),
                _op("ROET", "divide", "T0", "EAVG", "ratio"),
                _op("ROEP", "divide", "P0", "EPAVG", "ratio"),
                _op("R", "divide", "ROET", "ROEP", "times"),
            ],
            "R",
            ticker=ticker,
            period=p0,
            unit="times",
        )
    raise AssertionError(f"Thiếu gold plan cho {qid}")


@pytest.mark.skipif(
    not (SNAPSHOT_V2_PATH.is_file() and DEV27_ZIP_PATH.is_file()),
    reason="Cần Snapshot v2.0 và dev-27-v1.1.zip trong runs/phase4/tv4-v1/handoff hoặc runs/phase4",
)
def test_dev27_all_gold_plans_pass_on_snapshot_v2() -> None:
    with zipfile.ZipFile(DEV27_ZIP_PATH, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        questions = json.loads(zf.read("questions.for-runner.json").decode("utf-8"))
        gold_map = {
            item["question_id"]: item
            for item in json.loads(zf.read("gold.json").decode("utf-8"))
        }

    assert _sha256_file(SNAPSHOT_V2_PATH) == manifest["snapshot_sha256"]

    _, _, vn30 = load_reference_tables()
    store = build_fact_store(pd.read_csv(SNAPSHOT_V2_PATH), vn30)
    known_tickers = set(store.tickers())

    assert len(questions) == 27
    failures: list[str] = []
    for q_item in questions:
        qid = q_item["question_id"]
        q_text = q_item["question"]
        q_date = q_item["question_date"]
        g_raw = dict(gold_map[qid])
        if g_raw.get("metric") is None:
            g_raw["metric"] = "__non_empty__"
        gold = GoldCase.from_dict(g_raw)

        payload = _gold_plan_for_case(qid, gold.ticker or "", gold.period or "")
        parsed = parse_c22_response(payload, as_of=q_date)
        v_issues = verify_c22_response(q_text, parsed, known_tickers=known_tickers)
        if v_issues:
            failures.append(f"{qid} verifier: {[i.to_dict() for i in v_issues]}")
            continue

        out = run_c22_offline(
            store,
            payload,
            question=q_text,
            question_id=qid,
            question_date=q_date,
            verify=True,
        )
        contract_errors = validate_output_contract(out)
        if out.status.value == "ok" and (not out.inputs or any(not ref.source_report_id for ref in out.inputs)):
            failures.append(f"{qid} missing source_report_id")
        if contract_errors:
            failures.append(f"{qid} contract: {contract_errors}")
            continue

        score = score_phase4_case(gold, out.to_dict())
        if not score.behavior_correct:
            failures.append(
                f"{qid} score: errors={score.errors} pred_status={out.status.value} "
                f"pred_val={out.value} gold_val={gold.value} pred_unit={out.unit} gold_unit={gold.unit} "
                f"pred_period={out.period} gold_period={gold.period}"
            )

    assert not failures, "\n".join(failures)


def test_verifier_checks_profit_share_scope_and_cumulative_period():
    from fin_assistant.c22.verifier import SOFT_VERIFIER_CODES

    question = "Bao nhiêu phần LNST hợp nhất MSN năm 2024 thuộc cổ đông mẹ? Trả tỷ lệ."
    plan = _plan(
        [
            _lk("T", "npat", "MSN", "FY2024"),
            _lk("P", "npat_parent", "MSN", "FY2024"),
            _op("N", "subtract", "T", "P", "VND"),
            _op("R", "divide", "N", "T", "ratio"),
        ],
        "R", ticker="MSN", period="FY2024", unit="ratio",
    )
    issues = verify_c22_response(question, parse_c22_response(plan), known_tickers={"MSN"})
    assert {"profit_share_scope_mismatch"} <= {i.code for i in issues} - SOFT_VERIFIER_CODES
    nci_question = "Phần LNST còn lại sau khi loại phần của cổ đông mẹ chiếm tỷ lệ nào trong LNST hợp nhất MSN năm 2024?"
    assert not verify_c22_response(nci_question, parse_c22_response(plan), known_tickers={"MSN"})

    question = "Tính tỷ trọng LNST mẹ trong tổng LNST hợp nhất cộng dồn hai năm 2024 và 2025 của VHM theo tỷ lệ."
    plan = _gold_plan_for_case("D405", "VHM", "FY2025")
    assert not verify_c22_response(question, parse_c22_response(plan), known_tickers={"VHM"})
    plan["plan"]["output_period"] = "FY2024"
    issues = verify_c22_response(question, parse_c22_response(plan), known_tickers={"VHM"})
    assert {"aggregate_period_mismatch"} <= {i.code for i in issues} - SOFT_VERIFIER_CODES

    nci_rev_q = "MSN có mức chênh lãi sau thuế của cổ đông thiểu số bằng bao nhiêu phần trăm mức chênh lãi sau thuế của toàn tập đoàn? Tính cả hai mức bằng số 2025 trừ số 2024."
    nci_rev_plan = _plan(
        [
            _lk("P25", "npat_parent", "MSN", "FY2025"),
            _lk("T25", "npat", "MSN", "FY2025"),
            _lk("P24", "npat_parent", "MSN", "FY2024"),
            _lk("T24", "npat", "MSN", "FY2024"),
            _op("N25", "subtract", "P25", "T25", "VND"),
            _op("N24", "subtract", "P24", "T24", "VND"),
            _op("R", "divide", "N25", "N24", "ratio"),
        ],
        "R", ticker="MSN", period="FY2025", unit="ratio",
    )
    nci_rev_issues = verify_c22_response(nci_rev_q, parse_c22_response(nci_rev_plan), known_tickers={"MSN"})
    assert {"profit_change_ratio_mismatch"} <= {i.code for i in nci_rev_issues} - SOFT_VERIFIER_CODES
    assert not verify_c22_response(nci_rev_q, parse_c22_response(_gold_plan_for_case("D411", "MSN", "FY2025")), known_tickers={"MSN"})

    single_period_nci_plan = _plan(
        [
            _lk("T25", "npat", "MSN", "FY2025"),
            _lk("P25", "npat_parent", "MSN", "FY2025"),
            _lk("T24", "npat", "MSN", "FY2024"),
            _op("N25", "subtract", "T25", "P25", "VND"),
            _op("DT", "subtract", "T25", "T24", "VND"),
            _op("R", "divide", "N25", "DT", "ratio"),
        ],
        "R", ticker="MSN", period="FY2025", unit="ratio",
    )
    issues = verify_c22_response(nci_rev_q, parse_c22_response(single_period_nci_plan), known_tickers={"MSN"})
    assert {"profit_change_ratio_mismatch"} <= {i.code for i in issues} - SOFT_VERIFIER_CODES


def test_verifier_distinguishes_noncontrolling_profit_from_balance_sheet_nci():
    question = (
        "Trong mức chênh lãi sau thuế hợp nhất MSN giữa 2025 và 2024, phần chênh lãi phân bổ cho "
        "cổ đông thiểu số đóng góp tỷ lệ bao nhiêu? Lấy năm sau trừ năm trước cho cả hai."
    )
    plan = _plan(
        [
            _lk("T25", "npat", "MSN", "FY2025"),
            _lk("T24", "npat", "MSN", "FY2024"),
            _lk("N25", "nci", "MSN", "FY2025"),
            _lk("N24", "nci", "MSN", "FY2024"),
            _op("DN", "subtract", "N25", "N24", "VND"),
            _op("DT", "subtract", "T25", "T24", "VND"),
            _op("R", "divide", "DN", "DT", "ratio"),
        ],
        "R", ticker="MSN", period="FY2025", unit="ratio",
    )
    issues = verify_c22_response(question, parse_c22_response(plan), known_tickers={"MSN"})
    assert {issue.step_id for issue in issues if issue.code == "metric_confusion"} == {"N25", "N24"}
    correct = _gold_plan_for_case("D411", "MSN", "FY2025")
    assert not verify_c22_response(question, parse_c22_response(correct), known_tickers={"MSN"})


@pytest.mark.parametrize("question", [
    "Lấy ROE mẹ làm mốc, ROE toàn bộ của SAB năm 2023 gấp bao nhiêu lần ROE mẹ?",
    "So với ROE mẹ, ROE toàn bộ của SAB năm 2023 cao gấp bao nhiêu lần?",
    "ROE mẹ được lấy làm mẫu số. Tính tỷ số ROE toàn bộ chia cho ROE mẹ của SAB năm 2023.",
    "ROE toàn bộ của SAB năm 2023 gấp ROE mẹ mấy lần?",
    "ROE toàn bộ của SAB năm 2023 chia ROE mẹ được bao nhiêu lần?",
    "Chia ROE toàn bộ cho ROE mẹ của SAB năm 2023 được mấy lần?",
    "Hãy chia ROE toàn bộ của SAB năm 2023 cho ROE mẹ.",
])
def test_verifier_orders_roe_by_comparison_even_if_base_is_mentioned_first(question):
    question += " Dùng vốn bình quân đầu và cuối năm cho cả hai chỉ số."
    correct = _gold_plan_for_case("D427", "SAB", "FY2023")
    assert not verify_c22_response(question, parse_c22_response(correct), known_tickers={"SAB"})
    step = next(s for s in correct["plan"]["steps"] if s["step_id"] == correct["plan"]["output_step"])
    step["operands"].reverse()
    issues = verify_c22_response(question, parse_c22_response(correct), known_tickers={"SAB"})
    assert "roe_scope_order_mismatch" in {issue.code for issue in issues}


def test_verifier_requires_matching_profit_and_equity_in_explicit_roe_comparison():
    question = (
        "ROE toàn bộ gấp bao nhiêu lần ROE mẹ của SAB năm 2023? "
        "Dùng vốn bình quân đầu và cuối năm cho cả hai chỉ số."
    )
    plan = _plan(
        [
            _lk("T", "npat", "SAB", "FY2023"),
            _lk("P", "npat_parent", "SAB", "FY2023"),
            _lk("E0", "equity_total", "SAB", "FY2023"),
            _lk("E1", "equity_total", "SAB", "FY2022"),
            _op("E", "avg", "E0", "E1", "VND"),
            _op("N", "subtract", "T", "P", "VND"),
            _op("A", "divide", "N", "E", "ratio"),
            _op("B", "divide", "T", "E0", "ratio"),
            _op("R", "divide", "A", "B", "times"),
        ],
        "R", ticker="SAB", period="FY2023", unit="times",
    )
    issues = verify_c22_response(question, parse_c22_response(plan), known_tickers={"SAB"})
    assert any(issue.code == "roe_operand_scope_mismatch" and issue.step_id == "A" for issue in issues)
    gold = parse_c22_response(_gold_plan_for_case("D427", "SAB", "FY2023"))
    assert not verify_c22_response(question, gold, known_tickers={"SAB"})


@pytest.mark.parametrize(("question", "good", "wrong", "error"), [
    ("Doanh thu thuần quý 3/2024 của SAB?", "2024Q3", "9M2024", "quarter_vs_ytd_mismatch"),
    ("Doanh thu thuần Q3/2024 của SAB?", "2024Q3", "2024Q2", "flow_window_mismatch"),
    ("Doanh thu thuần 6 tháng đầu năm 2024 của SAB?", "6M2024", "9M2024", "flow_window_mismatch"),
    ("Doanh thu thuần 6T2024 của SAB?", "6M2024", "2024Q2", "quarter_vs_ytd_mismatch"),
    ("Doanh thu thuần từ đầu năm đến hết quý 3/2024 của SAB?", "9M2024", "6M2024", "flow_window_mismatch"),
    ("Doanh thu thuần lũy kế 12 tháng năm 2024 của SAB?", "FY2024", "9M2024", "flow_window_mismatch"),
])
def test_t6_flow_window_checks_length(question, good, wrong, error):
    def issues(metric, period):
        payload = _plan([_lk("Q1", metric, "SAB", period)], "Q1", ticker="SAB", period=period, unit="VND")
        return {issue.code for issue in verify_c22_response(question, parse_c22_response(payload), known_tickers={"SAB"})}

    assert not issues("net_revenue", good)
    assert error in issues("net_revenue", wrong)
    assert not issues("total_assets", "2024-06-30") & {"flow_window_mismatch", "quarter_vs_ytd_mismatch"}


@pytest.mark.parametrize(("phrase", "part", "whole", "ticker"), [
    ("nợ phải trả trong tổng tài sản", "total_liabilities", "total_assets", "SAB"),
    ("lợi nhuận gộp trong doanh thu thuần", "gross_profit", "net_revenue", "SAB"),
    ("thu nhập lãi thuần trong tổng thu nhập hoạt động", "bank_nii", "bank_toi", "VCB"),
    ("vốn mẹ trong tổng vốn chủ", "equity_parent", "equity_total", "SAB"),
])
def test_explicit_share_checks_order(phrase, part, whole, ticker):
    def issues(numerator, denominator):
        plan = _plan(
            [_lk("P", part, ticker, "FY2024"), _lk("T", whole, ticker, "FY2024"),
             _op("R", "divide", numerator, denominator, "ratio")],
            "R", ticker=ticker, period="FY2024", unit="ratio",
        )
        question = f"Tỷ trọng {phrase} của {ticker} năm 2024?"
        return {issue.code for issue in verify_c22_response(question, parse_c22_response(plan), known_tickers={ticker})}

    assert not issues("P", "T")
    assert "share_ratio_direction_mismatch" in issues("T", "P")
