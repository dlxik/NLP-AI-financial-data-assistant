"""Phần việc của TV2 trong kế hoạch vòng 2 GĐ4: mã ROE/ROA, toán hạng viết gộp, JSON gửi lại, định tuyến B0."""

from __future__ import annotations

import csv
import json
from typing import Any

import pandas as pd
import pytest

from fin_assistant.b0.system import B0System
from fin_assistant.c22 import MethodC22, parse_c22_response, run_c22_offline, verify_c22_response
from fin_assistant.c22.router import route
from fin_assistant.evaluation import GoldCase
from fin_assistant.method_c.language import CLanguageError
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict
from fin_assistant.pipelines.config import LLMConfig
from fin_assistant.pipelines.llm_client import MockLLMClient
from fin_assistant.semantic.store import FactStore, make_companies
from scripts.probe_c22_paraphrases import CASES as PARAPHRASES
from scripts.probe_c22_paraphrases import CASES_ROUND2, _wrong_plan
from scripts.tv4_dev38 import fixed_dev38
from tests.c22.test_c22_dev27_gold_plans import ROOT, _gold_plan_for_case, _lk, _op, _plan, score_phase4_case
from tests.c22.test_c22_tv2_dev65 import _fact, _plans38, _run

ROE_CASES = [c for c in fixed_dev38(True)[1] if c["id"] in ("D2R01", "D2R03", "D2R05", "D2R07", "D2R09")]


# --- Mã ROE, ROA khi tính nhiều bước ------------------------------------------
@pytest.mark.parametrize("case", ROE_CASES, ids=lambda c: c["id"])
@pytest.mark.parametrize("declared", ["formula", None, "npat_parent"])
def test_dev38_multistep_roe_gets_catalog_code(case: dict[str, Any], declared: str | None) -> None:
    gold = dev_case_to_gold_dict(case)
    plan = _plans38(case, gold)["steps"]
    plan["plan"]["output_metric"] = declared
    _, out = _run(fixed_dev38(True)[0], plan, case["question"], qid=case["id"], date=case["question_date"])
    assert out.metric == "roe_ttm"
    assert score_phase4_case(GoldCase.from_dict(gold), out.to_dict()).behavior_correct

    # Khi mô hình ghi kỳ là FY2024, chỉ còn lệch nhãn kỳ (Hiền và Linh xử lý bằng accepted_periods).
    plan["plan"]["output_period"] = "FY2024"
    _, out = _run(fixed_dev38(True)[0], plan, case["question"], qid=case["id"], date=case["question_date"])
    score = score_phase4_case(GoldCase.from_dict(gold), out.to_dict())
    assert (out.metric, score.errors) == ("roe_ttm", ("period mismatch",))


@pytest.fixture(scope="module")
def store() -> FactStore:
    rows = []
    for year, k in ((2024, 1.0), (2023, 0.9), (2022, 0.8)):
        for item, value in {
            "IS.NPAT": 130e9, "IS.NPAT_PARENT": 110e9, "BS.TOTAL_ASSETS": 2600e9, "BS.TOTAL_LIABILITIES": 1600e9,
            "BS.EQUITY_TOTAL": 1000e9, "BS.NCI": 60e9, "BS.EQUITY_PARENT": 940e9, "IS.NET_REVENUE": 3000e9, "IS.GROSS_PROFIT": 700e9,
        }.items():
            rows.append(_fact("AAA", year, item, value * k, f"syn:{item}:{year}", f"AAA_{year}"))
    return FactStore(pd.DataFrame(rows), make_companies([("AAA", "non_financial")]))


def _avg_ratio(num: str, bal: str, *, num_period: str = "FY2024", periods: tuple[str, str] = ("FY2024", "FY2023"), op: str = "avg", unit: str = "ratio"):
    steps = [_lk("Q1", num, "AAA", num_period), _lk("Q2", bal, "AAA", periods[0]), _lk("Q3", bal, "AAA", periods[1]),
             _op("Q4", op, "Q2", "Q3", "VND"), _op("Q5", "divide", "Q1", "Q4", unit)]
    return _plan(steps, "Q5", ticker="AAA", period="FY2024", unit=unit)


@pytest.mark.parametrize(("plan", "metric"), [
    (_avg_ratio("npat_parent", "equity_parent"), "roe_ttm"),
    (_avg_ratio("npat", "equity_total"), "roe_total"),
    (_avg_ratio("npat", "total_assets"), "roa_ttm"),
    (_avg_ratio("npat", "total_assets", periods=("2023-12-31", "2024Q4")), "roa_ttm"),
    # Gần giống nhưng không phải công thức danh mục
    (_avg_ratio("npat", "equity_parent"), "formula"),
    (_avg_ratio("npat_parent", "equity_total"), "formula"),
    (_avg_ratio("npat", "total_assets", periods=("FY2023", "FY2022")), "formula"),
    (_avg_ratio("npat", "total_assets", op="add"), "formula"),
    (_avg_ratio("npat", "total_assets", unit="times"), "formula"),
    (_gold_plan_for_case("D415", "AAA", "FY2024"), "formula"),
    (_plan([_lk("A", "npat_parent", "AAA", "FY2024"), _lk("B", "equity_parent", "AAA", "FY2024"), _op("R", "divide", "A", "B", "ratio")],
           "R", ticker="AAA", period="FY2024", unit="ratio"), "formula"),
    (_plan([_lk("A", "npat", "AAA", "FY2024"), _lk("B", "net_revenue", "AAA", "FY2023"), _op("R", "divide", "A", "B", "ratio")],
           "R", ticker="AAA", period="FY2024", unit="ratio"), "formula"),
])
def test_catalog_code_needs_the_exact_formula(store: FactStore, plan: dict[str, Any], metric: str) -> None:
    out = run_c22_offline(store, plan, question="Ví dụ?", question_id="T", question_date="2026-12-01")
    assert (out.status.value, out.metric) == ("ok", metric)


# --- Toán hạng viết gộp ---------------------------------------------------------
def _roa_with(operand_a: str, operand_b: str, **extra: Any) -> dict[str, Any]:
    steps = [_lk("Q1", "npat", "AAA", "FY2024"), _op("Q4", "avg", operand_a, operand_b, "VND"), _op("Q5", "divide", "Q1", "Q4", "ratio")]
    plan = _plan(steps, "Q5", ticker="AAA", period="FY2024", unit="ratio")
    plan["plan"].update(extra)
    return plan


@pytest.mark.parametrize("operands", [
    ("lookup [total_assets, FY2024]", "lookup [total_assets, FY2023]"),
    ("total_assets FY2024", "total_assets FY2023"),
    ("lookup total_assets AAA FY2024", "lookup total_assets AAA FY2023"),
    ("total_assets@2024-12-31", "total_assets@2023-12-31"),
])
def test_inline_operands_become_lookup_steps(store: FactStore, operands: tuple[str, str]) -> None:
    raw = _roa_with(*operands)
    before = json.dumps(raw, ensure_ascii=False)
    issues, out = _run(store, raw, "ROA năm 2024 của AAA nếu lấy LNST hợp nhất chia tài sản bình quân đầu và cuối năm?")
    assert issues == [] and out.metric == "roa_ttm"
    assert out.value == pytest.approx(130e9 / (2600e9 * 0.95))
    assert json.dumps(raw, ensure_ascii=False) == before  # không sửa JSON gốc của mô hình
    assert out.details["c22_trace"]["plan"]["split_operands"] == list(operands)


def test_inline_operand_reuses_an_existing_step() -> None:
    raw = _roa_with("lookup [total_assets, FY2024]", "Q2")
    raw["plan"]["steps"].insert(1, _lk("Q2", "total_assets", "AAA", "FY2024"))
    plan = parse_c22_response(raw).plan
    assert len(plan.steps) == 4 and plan.step_map()["Q4"].operands == ("Q2", "Q2")


@pytest.mark.parametrize("operand", [
    "lookup [total_assets]", "FY2023", "lookup [assets, FY2023]", "total_assets FY2023 FY2022", "total_assets nci FY2023",
    "avg(total_assets, FY2023)", "total_assets latest", "100",
])
def test_incomplete_inline_operand_is_still_an_error(operand: str) -> None:
    with pytest.raises(CLanguageError, match="không phải step_id"):
        parse_c22_response(_roa_with("lookup [total_assets, FY2024]", operand))


def test_inline_operand_without_a_unique_ticker_is_an_error() -> None:
    raw = _roa_with("lookup [total_assets, FY2024]", "lookup [total_assets, FY2023]")
    raw["plan"]["steps"].insert(1, _lk("Q2", "npat", "BBB", "FY2024"))
    with pytest.raises(CLanguageError, match="không phải step_id"):
        parse_c22_response(raw)


def test_parser_drops_only_an_unreferenced_output_placeholder() -> None:
    plan = _gold_plan_for_case("D410", "AAA", "FY2024")["plan"]
    placeholder = _lk("output_step", "nci", "AAA", "FY2024")
    plan["steps"].append(placeholder)
    parsed = parse_c22_response({"plan": plan}).plan
    assert parsed.output_step == plan["output_step"]
    assert "output_step" not in parsed.step_map()
    assert plan["steps"][-1] is placeholder

    for output in ("missing", "output_step", None):
        with pytest.raises(CLanguageError, match="không được đặt là"):
            parse_c22_response({"plan": {**plan, "output_step": output}})
    for field in ("depends_on", "operands"):
        plan["steps"][0][field] = ["output_step"]
        with pytest.raises(CLanguageError, match="không được đặt là"):
            parse_c22_response({"plan": plan})
        del plan["steps"][0][field]


def test_output_period_range_still_requires_an_explicit_fix() -> None:
    payload = _gold_plan_for_case("D405", "AAA", "FY2025")
    payload["plan"]["output_period"] = "FY2024-FY2025"
    with pytest.raises(CLanguageError, match="Năm cuối là FY2025") as exc:
        parse_c22_response(payload)
    assert exc.value.category == "period_outside_language"
    assert "FY2024" not in str(exc.value)
    assert payload["plan"]["output_period"] == "FY2024-FY2025"

    payload["plan"]["output_period"] = "FY2025"
    assert parse_c22_response(payload).plan.output_period == "FY2025"
    for step in payload["plan"]["steps"]:
        if step.get("metric") == "npat_parent":
            step["metric"] = "nci"
    issues = verify_c22_response(
        "Phần LNST mẹ chiếm tỷ lệ nào trong LNST hợp nhất cộng dồn hai năm 2024 và 2025 của AAA?",
        parse_c22_response(payload),
        known_tickers={"AAA"},
    )
    assert any(issue.code == "metric_confusion" for issue in issues)


def test_missing_clarify_metric_is_inferred_only_for_the_two_roe_choices() -> None:
    payload = _gold_plan_for_case("D425", "AAA", "FY2024")
    payload["plan"]["metric"] = None
    parsed = parse_c22_response(payload).plan
    assert parsed.metric == "roe_ttm"
    assert set(parsed.candidates) == {"roe_ttm", "roe_total"}
    assert parsed.period == "FY2024"
    payload["plan"]["candidates"] = ["roe_ttm", "roa_ttm"]
    with pytest.raises(CLanguageError):
        parse_c22_response(payload)


@pytest.mark.parametrize(("qid", "ticker", "period", "variants"), CASES_ROUND2, ids=[row[0] for row in CASES_ROUND2])
def test_verifier_on_round2_paraphrases(qid, ticker, period, variants) -> None:
    correct = parse_c22_response(_gold_plan_for_case(qid, ticker, period))
    wrong = parse_c22_response(_wrong_plan(qid, ticker, period))
    for question in variants:
        assert not verify_c22_response(question, correct, known_tickers={ticker}), question
        assert verify_c22_response(question, wrong, known_tickers={ticker}), question


def test_nci_reconciliation_flags_the_profit_operand_not_balance_lookups() -> None:
    wrong = parse_c22_response(_wrong_plan("D421", "AAA", "FY2023"))
    issues = verify_c22_response(
        "Lợi ích không kiểm soát của AAA thay đổi bao nhiêu trong năm 2023 sau khi trừ LNST thuộc nhóm cổ đông này?",
        wrong,
        known_tickers={"AAA"},
    )
    assert [(issue.code, issue.step_id) for issue in issues] == [("metric_confusion", "Q4")]


def test_negative_closing_balance_does_not_block_catalog_roe() -> None:
    plan = parse_c22_response(_wrong_plan("D415", "AAA", "FY2024"))
    issues = verify_c22_response(
        "ROE mẹ của AAA năm 2024 gấp mấy lần ROA hợp nhất? Không dùng số dư cuối năm làm mẫu số.",
        plan,
        known_tickers={"AAA"},
    )
    assert not issues


@pytest.mark.parametrize("basis", [
    "số cuối năm", "số dư chốt năm", "số dư lúc kết thúc năm", "số dư tại thời điểm khóa sổ",
])
def test_closing_balance_roe_and_roa_require_explicit_calculation(basis: str) -> None:
    question = f"Dùng {basis} 2024, ROE mẹ của AAA bằng mấy lần ROA hợp nhất?"
    correct = parse_c22_response(_gold_plan_for_case("D415", "AAA", "FY2024"))
    averaged = parse_c22_response(_wrong_plan("D415", "AAA", "FY2024"))
    assert not verify_c22_response(question, correct, known_tickers={"AAA"})
    issues = verify_c22_response(question, averaged, known_tickers={"AAA"})
    assert {issue.step_id for issue in issues if issue.code == "metric_confusion"} == {"Q1", "Q2"}


def test_fiscal_year_end_date_does_not_require_closing_balance() -> None:
    question = "ROE mẹ của AAA gấp mấy lần ROA hợp nhất cho năm kết thúc 31/12/2024?"
    plan = parse_c22_response(_wrong_plan("D415", "AAA", "FY2024"))
    assert not verify_c22_response(question, plan, known_tickers={"AAA"})


@pytest.mark.parametrize(("question", "metric"), [
    ("LNST của cổ đông mẹ AAA năm 2024 là bao nhiêu, không tính phần cổ đông không kiểm soát?", "npat_parent"),
    ("LNST cổ đông mẹ AAA năm 2024 không gồm phần của cổ đông không kiểm soát là bao nhiêu?", "npat_parent"),
    ("LNST hợp nhất của AAA năm 2024, đã gồm phần cổ đông không kiểm soát, là bao nhiêu?", "npat"),
])
def test_profit_scope_qualifier_does_not_request_nci_profit(question: str, metric: str) -> None:
    def issues_for(lookup_metric: str):
        plan = _plan([_lk("Q1", lookup_metric, "AAA", "FY2024")], "Q1", ticker="AAA", period="FY2024", unit="VND")
        return verify_c22_response(question, parse_c22_response(plan), known_tickers={"AAA"})

    assert not issues_for(metric)
    assert any(issue.code == "metric_confusion" for issue in issues_for("nci"))


# --- JSON gửi lại khi sửa lỗi -----------------------------------------------------
def test_repair_prompt_keeps_the_whole_13_step_plan(store: FactStore) -> None:
    good = _gold_plan_for_case("D427", "AAA", "FY2024")
    bad = json.loads(json.dumps(good))
    bad["plan"]["steps"][-1]["unit"] = bad["plan"]["output_unit"] = "ratio"
    assert 1600 < len(json.dumps(bad, ensure_ascii=False)) < 4000
    prompts: list[str] = []

    def respond(_system: str, user: str, _cfg: LLMConfig) -> str:
        prompts.append(user)
        return json.dumps(bad if len(prompts) == 1 else good, ensure_ascii=False)

    pipe = MethodC22(LLMConfig(model="mock", max_repair_calls=1), MockLLMClient(responder=respond), store)
    question = "Với AAA năm 2024 tôi muốn cả hai phạm vi. ROE toàn bộ gấp bao nhiêu lần ROE mẹ? Dùng LNST và vốn bình quân đầu cuối năm."
    assert pipe.run_question("Q", question, question_date="2026-12-01").output.unit == "times"
    sent = prompts[1].split("[JSON LƯỢT TRƯỚC CỦA BẠN]:\n")[1].split("\n\n[LỖI")[0]
    assert json.loads(sent) == bad


# --- Định tuyến B0 / C2.2 -----------------------------------------------------------
@pytest.fixture(scope="module")
def router_b0() -> B0System:
    """Kho chỉ có danh mục mã: quyết định định tuyến không phụ thuộc số liệu."""
    with (ROOT / "benchmark/dev/phase4/tasks.csv").open(encoding="utf-8-sig", newline="") as fh:
        tickers = sorted({r["ticker"] for r in csv.DictReader(fh)} | {"FPT", "VCB"})
    companies = make_companies([(t, "bank" if t in ("ACB", "BID", "VCB") else "non_financial") for t in tickers])
    return B0System(FactStore(pd.DataFrame([_fact("FPT", 2024, "IS.NPAT", 1e12, "syn", "syn")]), companies))


def test_router_sends_every_multistep_dev_question_to_c22(router_b0: B0System) -> None:
    with (ROOT / "benchmark/dev/phase4/tasks.csv").open(encoding="utf-8-sig", newline="") as fh:
        dev27 = {r["id"]: r["question"] for r in csv.DictReader(fh)}
    assert {qid for qid, q in dev27.items() if route(router_b0, q).target == "B0"} == {"D416"}
    for _, _, _, variants in PARAPHRASES:
        assert all(route(router_b0, q).target == "C2.2" for q in variants)


def test_router_keeps_all_dev38_questions_on_b0() -> None:
    dev38_store, cases, _ = fixed_dev38(True)
    b0 = B0System(dev38_store)
    assert all(route(b0, c["question"], c["question_date"]).target == "B0" for c in cases)


@pytest.mark.parametrize(("question", "target"), [
    ("LNST cổ đông mẹ của FPT năm 2024 là bao nhiêu?", "B0"),
    ("Tổng tài sản FPT cuối năm 2024 bằng bao nhiêu?", "B0"),
    ("Vốn chủ của FPT cuối năm 2024 là bao nhiêu?", "C2.2"),  # chưa rõ vốn mẹ hay vốn hợp nhất
    ("Vốn chủ hợp nhất của FPT cuối năm 2024 là bao nhiêu?", "C2.2"),
    ("LNST của FPT năm 2024 trừ phần cổ đông mẹ là bao nhiêu?", "C2.2"),
    ("LNST FPT năm 2024 gấp mấy lần năm 2023?", "C2.2"),
    ("LNST của FPT là bao nhiêu?", "C2.2"),
])
def test_router_on_new_wording(router_b0: B0System, question: str, target: str) -> None:
    decision = route(router_b0, question)
    assert decision.target == target, decision.reason
