"""TV2 kiểm C2.2 bằng kế hoạch chuẩn trên 38 Dev cũ và 27 Dev mới (không gọi mô hình).

- 38 câu cũ: kho dựng từ ``inputs``/``source_refs`` trong ``real-cases.json``.
- 27 câu mới: kho chỉ gồm các dòng Snapshot v2.0 mà TV4 trích trong ``solutions.json``
  (bỏ qua nếu máy không có gói bàn giao). Test trên toàn Snapshot nằm ở ``test_c22_dev27_gold_plans``.
- 38 câu cũ trên Snapshot v2.0: 14 câu lệch vì Gold lấy phiên bản báo cáo khác (bỏ qua nếu thiếu Snapshot).
- 9 lỗi tìm thấy ngày 20/12/2026 (U1–U4, R1–R2, T1–T3) đã sửa, mỗi lỗi có một test hồi quy.
"""

from __future__ import annotations

import csv
import io
import json
import math
import zipfile
from typing import Any

import pandas as pd
import pytest

from fin_assistant.c22 import parse_c22_response, run_c22_offline, verify_c22_response
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import GoldCase
from fin_assistant.method_c.language import CLanguageError
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict
from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.semantic.store import FactStore, make_companies
from scripts.tv4_dev38 import fixed_dev38
from tests.c22.test_c22_dev27_gold_plans import (
    DEV27_ZIP_PATH,
    ROOT,
    SNAPSHOT_V2_PATH,
    _gold_plan_for_case,
    _lk,
    _op,
    _plan,
    score_phase4_case,
)

CASES38 = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_text(encoding="utf-8"))
QDATE = "2026-12-01"

_KEY_TO_ITEM = {
    "npat_parent": "IS.NPAT_PARENT",
    "npat": "IS.NPAT",
    "revenue": "IS.NET_REVENUE",
    "gross_profit": "IS.GROSS_PROFIT",
    "bank_nii": "IS.BANK_NII",
    "bank_toi": "IS.BANK_TOI",
    "equity": "BS.EQUITY_TOTAL",
    "nci_equity": "BS.NCI",
    "liabilities": "BS.TOTAL_LIABILITIES",
}


def _fact(ticker: str, year: int, item: str, value: float, ref: str, report: str) -> dict[str, Any]:
    flow = item.startswith("IS.")
    return {
        "ticker": ticker, "fiscal_year": year, "fiscal_quarter": 4,
        "period_type": "YTD" if flow else "Q", "item_code": item,
        "item_type": "flow" if flow else "stock", "value": value, "unit": "VND",
        "scope": "consolidated", "as_of_date": f"{year + 1}-03-31", "report_version": 1,
        "source_ref": ref, "source_report_id": report,
    }


def _run(store: FactStore, plan: dict[str, Any], question: str, *, qid: str = "T", date: str = QDATE):
    issues = verify_c22_response(
        question, parse_c22_response(plan, as_of=date), known_tickers=set(store.tickers())
    )
    out = run_c22_offline(store, plan, question=question, question_id=qid, question_date=date)
    assert validate_output_contract(out) == []
    return [i.code for i in issues], out


# --- 38 câu Dev cũ ----------------------------------------------------------
@pytest.fixture(scope="module")
def store38() -> FactStore:
    facts: dict[tuple, dict[str, Any]] = {}
    for case in CASES38:
        ticker = case["tickers"][0]
        for (key, value), ref in zip(case["inputs"].items(), case["source_refs"], strict=True):
            item, year = _KEY_TO_ITEM[key[:-2]], 2000 + int(key[-2:])
            row = _fact(ticker, year, item, value, f"{ref['document_id']}#p{ref['page']}#{ref['cell']}", ref["document_id"])
            assert facts.setdefault((ticker, year, item), row) == row
    tickers = sorted({k[0] for k in facts})
    groups = [(t, "bank" if t in ("VCB", "TCB") else "non_financial") for t in tickers]
    return FactStore(pd.DataFrame(facts.values()), make_companies(groups))


def _plans38(case: dict[str, Any], gold: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """``direct`` = một lượt tra chỉ số; ``steps`` = dựng lại từ các ô gốc."""
    t, metric, unit, period = case["tickers"][0], gold["metric"], gold["unit"], gold["period"]
    year = int(period.removeprefix("TTM@").removeprefix("FY")[:4])
    p0, p1 = f"FY{year}", f"FY{year - 1}"
    plans = {"direct": _plan([_lk("R", metric, t, period, unit)], "R", ticker=t, period=period, unit=unit)}
    steps = {
        "roe_ttm": [
            _lk("P0", "npat_parent", t, p0), _lk("E0", "equity_total", t, p0), _lk("N0", "nci", t, p0),
            _lk("E1", "equity_total", t, p1), _lk("N1", "nci", t, p1),
            _op("V0", "subtract", "E0", "N0", "VND"), _op("V1", "subtract", "E1", "N1", "VND"),
            _op("AV", "avg", "V0", "V1", "VND"), _op("R", "divide", "P0", "AV", "ratio"),
        ],
        "gross_margin": [_lk("A", "gross_profit", t, p0), _lk("B", "net_revenue", t, p0), _op("R", "divide", "A", "B", "ratio")],
        "net_margin": [_lk("A", "npat", t, p0), _lk("B", "net_revenue", t, p0), _op("R", "divide", "A", "B", "ratio")],
        "liabilities_to_equity": [_lk("A", "total_liabilities", t, p0), _lk("B", "equity_total", t, p0), _op("R", "divide", "A", "B", "times")],
    }.get(metric)
    if steps:
        plans["steps"] = _plan(steps, "R", ticker=t, period=period, unit=unit)
        plans["steps"]["plan"]["output_metric"] = metric
    return plans


@pytest.mark.parametrize("case", CASES38, ids=lambda c: c["id"])
def test_dev38_gold_plans(store38: FactStore, case: dict[str, Any]) -> None:
    gold = dev_case_to_gold_dict(case)
    for label, plan in _plans38(case, gold).items():
        issues, out = _run(store38, plan, case["question"], qid=case["id"], date=case["question_date"])
        assert issues == [], label
        score = score_phase4_case(GoldCase.from_dict(gold), out.to_dict())
        assert score.behavior_correct, (label, score.errors)
        assert {i.value for i in out.inputs} == {float(v) for v in case["inputs"].values()}, label
        assert all(i.source_ref and i.source_report_id for i in out.inputs)


@pytest.mark.parametrize("corrected", [False, True], ids=["legacy", "pdf-candidate"])
def test_dev38_on_tv4_source_tables(corrected: bool) -> None:
    """Hai bảng nguồn Dev 38 của TV4 (``--dev38-source``), kể cả bản đề xuất đính chính HPG."""
    store, cases, _ = fixed_dev38(corrected)
    for case in cases:
        gold = dev_case_to_gold_dict(case)
        for label, plan in _plans38(case, gold).items():
            issues, out = _run(store, plan, case["question"], qid=case["id"], date=case["question_date"])
            score = score_phase4_case(GoldCase.from_dict(gold), out.to_dict())
            assert (issues, score.behavior_correct) == ([], True), (case["id"], label, score.errors)


# Gold cũ lấy BCTC quý chưa kiểm toán hoặc số 2023 trình bày lại; Snapshot v2.0 có bản khác.
VERSION_MISMATCH_38 = {
    "D2R01", "D2R02", "D2R03", "D2R04", "D2R07", "D2R09", "D2R12",
    "D2R13", "D2R14", "D2R18", "D2R21", "D2R22", "D2R30", "D2R34",
}


@pytest.mark.skipif(not SNAPSHOT_V2_PATH.is_file(), reason="Cần Snapshot v2.0 trong data/snapshots/v2.0")
def test_dev38_on_snapshot_v2_differs_only_by_source_version() -> None:
    store = build_fact_store(pd.read_csv(SNAPSHOT_V2_PATH, low_memory=False), load_reference_tables()[2])
    wrong = set()
    for case in CASES38:
        gold = dev_case_to_gold_dict(case)
        outs = [_run(store, p, case["question"], qid=case["id"], date=case["question_date"])[1] for p in _plans38(case, gold).values()]
        # Tra thẳng và ghép bước phải cho cùng kết quả, kể cả khi lệch Gold.
        assert all(o.unit == outs[0].unit and math.isclose(o.value, outs[0].value, rel_tol=1e-12) for o in outs), case["id"]
        if not score_phase4_case(GoldCase.from_dict(gold), outs[0].to_dict()).behavior_correct:
            wrong.add(case["id"])
            assert {i.value for i in outs[0].inputs} != {float(v) for v in case["inputs"].values()}, case["id"]
    assert wrong == VERSION_MISMATCH_38


# --- 27 câu Dev mới ---------------------------------------------------------
@pytest.mark.skipif(not DEV27_ZIP_PATH.is_file(), reason="Cần dev-27-v1.1.zip trong runs/phase4")
def test_dev27_gold_plans_on_tv4_cells() -> None:
    with zipfile.ZipFile(DEV27_ZIP_PATH) as zf:
        solutions = json.loads(zf.read("solutions.json"))
        questions = {q["question_id"]: q for q in json.loads(zf.read("questions.for-runner.json"))}
    rows = {c["fact_id"]: c for s in solutions for c in s["cells"].values() if not c.get("missing")}
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(next(iter(rows.values()))))
    writer.writeheader()
    writer.writerows(rows.values())
    buf.seek(0)
    store = build_fact_store(pd.read_csv(buf), load_reference_tables()[2])

    assert len(solutions) == 27
    for sol in solutions:
        qid, gold = sol["gold"]["question_id"], dict(sol["gold"])
        gold["metric"] = gold["metric"] or "__non_empty__"
        plan = _gold_plan_for_case(qid, gold["ticker"], gold["period"])
        issues, out = _run(store, plan, questions[qid]["question"], qid=qid, date=questions[qid]["question_date"])
        assert issues == [], qid
        score = score_phase4_case(GoldCase.from_dict(gold), out.to_dict())
        assert score.behavior_correct, (qid, score.errors)
        want = {(c["source_ref"], c["source_report_id"], float(c["value"])) for c in sol["cells"].values() if not c.get("missing")}
        assert {(i.source_ref, i.source_report_id, i.value) for i in out.inputs} == want, qid


# --- Quy ước đơn vị trên cả 65 câu ------------------------------------------
def test_dev65_unit_convention() -> None:
    with (ROOT / "benchmark/dev/phase4/tasks.csv").open(encoding="utf-8-sig", newline="") as fh:
        items = [(r["id"], r["question"], r["unit"]) for r in csv.DictReader(fh) if r["unit"]]
    items += [(c["id"], c["question"], c["gold"]["unit"]) for c in CASES38]
    assert len(items) == 63  # 65 câu trừ D425, D426 (hỏi lại, không có đơn vị)
    for qid, question, unit in items:
        q = question.lower()
        asks_times = any(x in q for x in ("gấp mấy lần", "gấp bao nhiêu lần", "bằng bao nhiêu lần"))
        assert (unit == "times") == asks_times, qid
        assert (unit == "pp") == ("điểm phần trăm" in q), qid


# --- Ca biên trên số giả lập ------------------------------------------------
@pytest.fixture(scope="module")
def syn() -> FactStore:
    rows = []

    def add(ticker: str, year: int, **items: float) -> None:
        codes = {"rev": "IS.NET_REVENUE", "gp": "IS.GROSS_PROFIT", "np": "IS.NPAT", "npp": "IS.NPAT_PARENT",
                 "ta": "BS.TOTAL_ASSETS", "tl": "BS.TOTAL_LIABILITIES", "eq": "BS.EQUITY_TOTAL", "nci": "BS.NCI"}
        for key, value in items.items():
            rows.append(_fact(ticker, year, codes[key], value, f"syn:{ticker}:{year}:{codes[key]}", f"{ticker}_{year}Q4"))

    add("AAA", 2024, rev=1300e9, gp=500e9, np=130e9, ta=2600e9, tl=2000e9, eq=1000e9, nci=60e9)
    add("AAA", 2023, rev=1200e9, gp=400e9, np=120e9, ta=2400e9, tl=1500e9, eq=1000e9, nci=50e9)
    add("NEG", 2024, np=50e9, npp=50e9, eq=-100e9, nci=0.0)
    add("NEG", 2023, np=5e8)
    add("NEG", 2022, np=0.0)
    add("NEG", 2021, np=-5e9)
    add("SYNB", 2024, ta=5000e9)
    return FactStore(
        pd.DataFrame(rows),
        make_companies([("AAA", "non_financial"), ("NEG", "non_financial"), ("SYNB", "bank")]),
    )


def _pair(op: str, ticker: str, left: tuple[str, int], right: tuple[str, int], unit: str) -> dict[str, Any]:
    return _plan(
        [_lk("A", left[0], ticker, f"FY{left[1]}"), _lk("B", right[0], ticker, f"FY{right[1]}"), _op("R", op, "A", "B", unit)],
        "R", ticker=ticker, period=f"FY{left[1]}", unit=unit,
    )


@pytest.mark.parametrize(
    ("plan", "status", "warning", "first_error"),
    [
        (_pair("divide", "NEG", ("npat", 2023), ("npat", 2022), "ratio"), "not_meaningful", "denominator_near_zero", "R"),
        (_pair("pct_change", "NEG", ("npat", 2023), ("npat", 2022), "ratio"), "not_meaningful", "non_positive_base", "R"),
        (_pair("pct_change", "NEG", ("npat", 2022), ("npat", 2021), "ratio"), "not_meaningful", "non_positive_base", "R"),
        (_pair("subtract", "SYNB", ("total_assets", 2024), ("total_liabilities", 2024), "VND"), "missing_data", "missing_input", "B"),
        (_pair("divide", "NEG", ("equity_total", 2022), ("npat", 2022), "ratio"), "missing_data", "missing_input", "A"),
    ],
    ids=["chia-0", "goc-0", "goc-am", "thieu-o", "thieu-truoc-chia-0"],
)
def test_error_propagation(syn: FactStore, plan: dict[str, Any], status: str, warning: str, first_error: str) -> None:
    _, out = _run(syn, plan, "Ca biên?")
    assert (out.status.value, out.value) == (status, None)
    assert warning in {w.code.value for w in out.warnings}
    assert out.details["c22_trace"]["first_error_step"] == first_error


def test_not_yet_published(syn: FactStore) -> None:
    _, out = _run(syn, _pair("subtract", "AAA", ("equity_total", 2024), ("equity_total", 2023), "VND"), "Ca biên?", date="2025-01-15")
    assert out.status.value == "missing_data"
    assert {w.code.value for w in out.warnings} == {"not_yet_published"}


def test_runtime_rejects_mixed_units_even_if_declared_wrong(syn: FactStore) -> None:
    plan = _plan(
        [_lk("A", "net_revenue", "AAA", "FY2024"), _lk("B", "gross_margin", "AAA", "FY2024", "VND"), _op("R", "add", "A", "B", "VND")],
        "R", ticker="AAA", period="FY2024", unit="VND",
    )
    _, out = _run(syn, plan, "Ca biên?")
    assert (out.status.value, out.value) == ("not_meaningful", None)


@pytest.mark.parametrize("op", ["abs", "max", "min", "power", "sum"])
def test_unsupported_ops_are_rejected(op: str) -> None:
    with pytest.raises(CLanguageError):
        parse_c22_response(_pair(op, "AAA", ("npat", 2024), ("npat", 2023), "VND"))


def test_three_operands_and_constants_are_rejected() -> None:
    plan = _pair("avg", "AAA", ("npat", 2024), ("npat", 2023), "VND")
    for operands in (["A", "B", "A"], ["A", "4"]):
        plan["plan"]["steps"][-1]["operands"] = operands
        with pytest.raises(CLanguageError):
            parse_c22_response(plan)


# --- Hồi quy cho 9 lỗi đã sửa (U1–U4, R1–R2, T1–T3) --------------------------
def _leverage(sid: str, year: int) -> list[dict[str, Any]]:
    return [_lk(f"L{sid}", "total_liabilities", "AAA", f"FY{year}"), _lk(f"E{sid}", "equity_total", "AAA", f"FY{year}"),
            _op(f"D{sid}", "divide", f"L{sid}", f"E{sid}", "times")]


def _calc_rows(out: Any) -> dict[str, dict[str, Any]]:
    return {r["step_id"]: r for r in out.details["c22_trace"]["steps"] if "operands" in r}


def test_times_minus_times_is_times(syn: FactStore) -> None:
    # Lỗi cũ U1: times - times (từ VND/VND) trả nhãn pp
    plan = _plan([*_leverage("0", 2024), *_leverage("1", 2023), _op("R", "subtract", "D0", "D1", "times")],
                 "R", ticker="AAA", period="FY2024", unit="times")
    _, out = _run(syn, plan, "Nợ trên vốn AAA 2024 cao hơn 2023 bao nhiêu lần?")
    assert math.isclose(out.value, 0.5)
    assert out.unit == "times"


def test_vnd_over_vnd_honours_step_times(syn: FactStore) -> None:
    # Lỗi cũ U2: VND/VND khai unit=times, thiếu output_unit, trả ratio
    plan = _pair("divide", "AAA", ("total_assets", 2024), ("total_assets", 2023), "times")
    del plan["plan"]["output_unit"]
    issues, out = _run(syn, plan, "Tài sản AAA 2024 gấp mấy lần 2023?")
    assert issues == []
    assert out.unit == "times"


def test_verifier_catches_bang_bao_nhieu_lan(store38: FactStore) -> None:
    # Lỗi cũ U3: verifier bỏ sót 'bằng bao nhiêu lần' (6 câu Dev cũ)
    case = next(c for c in CASES38 if c["id"] == "D2R14")
    plan = _plans38(case, dev_case_to_gold_dict(case))["steps"]
    plan["plan"]["steps"][-1]["unit"] = plan["plan"]["output_unit"] = "ratio"
    issues, _ = _run(store38, plan, case["question"], date=case["question_date"])
    assert "unit_mismatch" in issues


def test_declared_pp_on_plain_ratio_is_reported(syn: FactStore) -> None:
    # Lỗi cũ U4: đơn vị khai khác đơn vị thực thi nhưng không báo
    plan = _pair("divide", "AAA", ("gross_profit", 2024), ("net_revenue", 2024), "pp")
    issues, out = _run(syn, plan, "Biên gộp AAA 2024 bao nhiêu điểm phần trăm?")
    assert issues or out.unit == "pp" or out.status.value != "ok"


def test_calc_step_lists_source_cells(syn: FactStore) -> None:
    # Lỗi cũ T1: bước tính trong trace chỉ có inputs_count, không có ô nguồn
    _, out = _run(syn, _pair("subtract", "AAA", ("equity_total", 2024), ("nci", 2024), "VND"), "Vốn mẹ AAA 2024?")
    refs = {i["source_ref"] for i in _calc_rows(out)["R"].get("inputs", [])}
    assert refs == {"syn:AAA:2024:BS.EQUITY_TOTAL", "syn:AAA:2024:BS.NCI"}


def test_intermediate_step_keeps_its_period(syn: FactStore) -> None:
    # Lỗi cũ T2: kỳ của bước trung gian bị ghi đè bằng output_period
    _, out = _run(syn, _gold_plan_for_case("D402", "AAA", "FY2024"), "Vốn mẹ AAA 2024 so với 2023?")
    assert "2023" in _calc_rows(out)["P1"]["period"]


def test_same_cell_is_deduplicated(syn: FactStore) -> None:
    # Lỗi cũ T3: cùng một ô bị lặp trong inputs do nhãn kỳ 2024Q4 và 2024-12-31
    _, out = _run(syn, _pair("subtract", "AAA", ("equity_total", 2024), ("equity_parent", 2024), "VND"), "AAA 2024?")
    refs = [i.source_ref for i in out.inputs]
    assert len(refs) == len(set(refs))


def test_near_zero_base_matches_semantic_layer(syn: FactStore) -> None:
    # Lỗi cũ R1: phép ghép bỏ qua ngưỡng gần 0 (1 tỷ) của RuleConfig
    direct = _plan([{**_lk("R", "npat", "NEG", "FY2024", "ratio"), "change": "yoy", "change_unit": "pct"}],
                   "R", ticker="NEG", period="FY2024", unit="ratio")
    _, semantic = _run(syn, direct, "LNST NEG 2024 so với 2023?")
    _, composed = _run(syn, _pair("pct_change", "NEG", ("npat", 2024), ("npat", 2023), "ratio"), "LNST NEG 2024 so với 2023?")
    assert semantic.status.value == "not_meaningful"
    assert composed.status is semantic.status


def test_negative_equity_is_not_meaningful(syn: FactStore) -> None:
    # Lỗi cũ R2: ROE ghép bước vẫn ra số khi vốn chủ âm
    plan = _plan(
        [_lk("P", "npat_parent", "NEG", "FY2024"), _lk("E", "equity_total", "NEG", "FY2024"), _lk("N", "nci", "NEG", "FY2024"),
         _op("V", "subtract", "E", "N", "VND"), _op("R", "divide", "P", "V", "ratio")],
        "R", ticker="NEG", period="FY2024", unit="ratio",
    )
    _, out = _run(syn, plan, "ROE mẹ NEG 2024 theo vốn cuối năm?")
    assert out.status.value == "not_meaningful"


# --- Không sửa quá tay -------------------------------------------------------
def test_negative_change_is_a_valid_denominator(syn: FactStore) -> None:
    # Kiểu D423: mẫu số là biến động âm (không phải số dư vốn chủ) vẫn có nghĩa.
    plan = _plan(
        [_lk("L0", "total_liabilities", "AAA", "FY2024"), _lk("L1", "total_liabilities", "AAA", "FY2023"),
         _lk("A0", "total_assets", "AAA", "FY2024"), _lk("A1", "total_assets", "AAA", "FY2023"),
         _op("DL", "subtract", "L0", "L1", "VND"), _op("DA", "subtract", "A1", "A0", "VND"),
         _op("R", "divide", "DL", "DA", "ratio")],
        "R", ticker="AAA", period="FY2024", unit="ratio",
    )
    _, out = _run(syn, plan, "Ca biên?")
    assert out.status.value == "ok"
    assert math.isclose(out.value, -2.5)


def test_small_ratio_denominator_is_not_near_zero(syn: FactStore) -> None:
    plan = _pair("divide", "AAA", ("net_margin", 2024), ("gross_margin", 2024), "times")
    for step in plan["plan"]["steps"][:2]:
        step["unit"] = "ratio"
    _, out = _run(syn, plan, "Biên ròng AAA 2024 bằng mấy lần biên gộp?")
    assert (out.status.value, out.unit) == ("ok", "times")


def test_times_can_scale_money(syn: FactStore) -> None:
    plan = _plan([*_leverage("0", 2024), _op("R", "multiply", "D0", "E0", "VND")], "R", ticker="AAA", period="FY2024", unit="VND")
    _, out = _run(syn, plan, "Ca biên?")
    assert (out.value, out.unit) == (2000e9, "VND")


def test_growth_lookup_is_not_mistaken_for_vnd(syn: FactStore) -> None:
    # Lượt tra có change=yoy trả ratio dù không khai unit; verifier không được báo nhầm là VND.
    step = {"step_id": "R", "op": "lookup", "metric": "npat", "tickers": ["AAA"], "period": "FY2024", "change": "yoy"}
    issues, out = _run(syn, _plan([step], "R", ticker="AAA", period="FY2024", unit="ratio"), "Tăng trưởng LNST AAA 2024 so với 2023?")
    assert (issues, out.unit) == ([], "ratio")


def test_wrong_label_on_right_answer_is_accepted(syn: FactStore) -> None:
    plan = _plan(
        [_lk("G", "gross_margin", "AAA", "FY2024", "ratio"), _lk("N", "net_margin", "AAA", "FY2024", "ratio"), _op("R", "diff_pp", "G", "N")],
        "R", ticker="AAA", period="FY2024", unit="ratio",
    )
    issues, out = _run(syn, plan, "Biên gộp AAA 2024 cao hơn biên ròng bao nhiêu điểm phần trăm?")
    assert (issues, out.unit) == ([], "pp")


def test_declared_output_unit_must_match_result(syn: FactStore) -> None:
    plan = _pair("divide", "AAA", ("gross_profit", 2024), ("net_revenue", 2024), "ratio")
    plan["plan"]["output_unit"] = "VND"
    issues, _ = _run(syn, plan, "Lãi gộp trên doanh thu AAA 2024?")
    assert issues == ["unit_mismatch"]
