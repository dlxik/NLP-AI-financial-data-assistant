"""C2.1 phải làm được cùng phép tính với C2.2 và nhận cùng thông tin trong prompt (không gọi mô hình)."""

from __future__ import annotations

import json
import zipfile

import pandas as pd
import pytest

from fin_assistant.c22 import C22_ALLOWED_METRICS, run_c22_offline
from fin_assistant.c22.prompt import _EXAMPLES, _catalog_table
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.evaluation import GoldCase
from fin_assistant.method_c import CLanguageError, MethodC, run_offline, v21
from fin_assistant.method_c.v21_prompt import EXAMPLES, plan_to_request
from fin_assistant.pipelines import LLMConfig, MockLLMClient
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict
from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.semantic.store import FactStore, make_companies
from scripts.tv4_dev38 import fixed_dev38
from tests.c22.test_c22_dev27_gold_plans import DEV27_ZIP_PATH, SNAPSHOT_V2_PATH, _gold_plan_for_case, score_phase4_case
from tests.c22.test_c22_tv2_dev65 import _fact, _plans38

DATE = "2026-12-01"
NUMERIC = [f"D{n}" for n in range(401, 428) if n not in (409, 424, 425, 426)]


@pytest.fixture(scope="module")
def syn() -> FactStore:
    values = {
        "IS.NPAT": (130e9, 120e9, 100e9), "IS.NPAT_PARENT": (110e9, 105e9, 90e9), "BS.TOTAL_ASSETS": (2600e9, 2400e9, 2200e9),
        "BS.TOTAL_LIABILITIES": (1600e9, 1450e9, 1300e9), "BS.EQUITY_TOTAL": (1000e9, 950e9, 900e9), "BS.NCI": (60e9, 50e9, 45e9),
    }
    rows = [_fact("AAA", 2024 - i, item, v, f"syn:{item}:{2024 - i}", f"AAA_{2024 - i}")
            for item, series in values.items() for i, v in enumerate(series)]
    rows.append(_fact("BNK", 2024, "BS.TOTAL_ASSETS", 5000e9, "syn:bank", "BNK_2024"))
    return FactStore(pd.DataFrame(rows), make_companies([("AAA", "non_financial"), ("BNK", "bank")]))


def _c21(store, obj, question="Ví dụ tổng hợp", date=DATE, qid="T"):
    out = run_offline(store, obj, question=question, question_id=qid, question_date=date, pipeline="C2.1",
                      language_version=v21.VERSION)
    assert validate_output_contract(out) == [] and out.pipeline == "C2.1"
    return out


@pytest.mark.parametrize("qid", NUMERIC)
def test_c21_matches_c22_on_dev_formulas(syn, qid) -> None:
    """Chạy trên số giả lập nên không cần Snapshot; hai bộ thực thi phải ra cùng số, đơn vị và ô nguồn."""
    plan = _gold_plan_for_case(qid, "AAA", "FY2024")
    a = _c21(syn, plan_to_request(plan))
    b = run_c22_offline(syn, plan, question="Ví dụ tổng hợp", question_id="T", question_date=DATE)
    assert a.status.value == b.status.value == "ok"
    assert a.value == pytest.approx(b.value, rel=1e-12)
    assert (a.unit, a.ticker, a.period) == (b.unit, b.ticker, b.period)
    assert set(a.inputs) == set(b.inputs)


@pytest.mark.skipif(not (SNAPSHOT_V2_PATH.is_file() and DEV27_ZIP_PATH.is_file()), reason="Cần Snapshot v2.0 và dev-27-v1.1.zip")
def test_c21_scores_all_dev27_gold_formulas_on_snapshot() -> None:
    with zipfile.ZipFile(DEV27_ZIP_PATH) as zf:
        golds = json.loads(zf.read("gold.json"))
        questions = {q["question_id"]: q for q in json.loads(zf.read("questions.for-runner.json"))}
    store = build_fact_store(pd.read_csv(SNAPSHOT_V2_PATH, low_memory=False), load_reference_tables()[2])
    assert len(golds) == 27
    for gold in golds:
        qid = gold["question_id"]
        request = plan_to_request(_gold_plan_for_case(qid, gold["ticker"], gold["period"]))
        out = _c21(store, request, questions[qid]["question"], questions[qid]["question_date"], qid)
        score = score_phase4_case(GoldCase.from_dict(gold | {"metric": gold["metric"] or "__non_empty__"}), out.to_dict())
        assert score.behavior_correct, (qid, request, score.errors)
        assert (out.ticker, out.period) == (gold["ticker"], gold["period"]), qid


def test_c21_on_all_dev38_questions() -> None:
    """Tra thẳng chỉ số phải đạt trọn điểm. Ghép từ ô gốc phải ra cùng số, nhưng C2.1 vẫn ghi mã ``formula``."""
    store, cases, _ = fixed_dev38(True)
    assert len(cases) == 38
    for case in cases:
        gold = dev_case_to_gold_dict(case)
        plans = _plans38(case, gold)
        args = case["question"], case["question_date"], case["id"]
        direct = _c21(store, plan_to_request(plans["direct"]), *args)
        score = score_phase4_case(GoldCase.from_dict(gold), direct.to_dict())
        assert score.behavior_correct, (case["id"], score.errors)
        if "steps" in plans:
            out = _c21(store, plan_to_request(plans["steps"]), *args)
            assert (out.value, out.unit, out.metric) == (pytest.approx(direct.value, rel=1e-12), direct.unit, "formula"), case["id"]


def test_times_only_applies_to_the_final_division(syn) -> None:
    base = {"kind": "formula", "ticker": "AAA", "period": "FY2024"}
    ratio = _c21(syn, base | {"formula": "total_assets / total_assets@FY2023"})
    times = _c21(syn, base | {"formula": "total_assets / total_assets@FY2023", "unit": "times"})
    assert (ratio.unit, times.unit) == ("ratio", "times") and ratio.value == times.value
    money = _c21(syn, base | {"formula": "equity_total - nci", "unit": "times"})
    assert (money.value, money.unit) == (940e9, "VND")
    with pytest.raises(CLanguageError):
        v21.parse(base | {"formula": "npat", "unit": "phần trăm"})


def test_balance_items_can_be_queried_directly(syn) -> None:
    for metric, value in (("equity_total", 1000e9), ("nci", 60e9)):
        out = _c21(syn, {"kind": "query", "op": "lookup", "metric": metric, "tickers": ["AAA"], "period": "2024-12-31"})
        assert (out.metric, out.value, out.period) == (metric, value, "2024-12-31")
        assert out.details["c_outcome"] == "expressed"
    with pytest.raises(CLanguageError):
        v21.parse({"kind": "query", "op": "rank", "metric": "nci", "universe": "all", "period": "FY2024"})
    with pytest.raises(CLanguageError):
        v21.parse({"kind": "formula", "ticker": "AAA", "period": "9M2024", "formula": "nci"})


def test_missing_bank_liabilities_is_missing_data_like_c22(syn) -> None:
    formula = _c21(syn, {"kind": "formula", "ticker": "BNK", "period": "FY2024", "formula": "total_assets - total_liabilities"})
    query = _c21(syn, {"kind": "query", "op": "lookup", "metric": "total_liabilities", "tickers": ["BNK"], "period": "FY2024"})
    assert formula.status.value == query.status.value == "missing_data"
    assert (formula.ticker, formula.period) == ("BNK", "FY2024")


def test_prompt_gives_c21_the_same_information_as_c22(syn) -> None:
    prompt = v21.PROMPT
    assert _catalog_table() in prompt
    assert [q for q, _ in EXAMPLES] == [q for q, _ in _EXAMPLES]
    for question, request in EXAMPLES:
        assert question in prompt and json.dumps(request, ensure_ascii=False) in prompt
        v21.parse(request)
    for rule in ("KHÔNG phải LNST", "equity_total - nci", "gấp mấy lần", "điểm phần trăm", "avg(", "CẢ HAI phạm vi", "bank_nii"):
        assert rule in prompt
    for real in ("FPT", "HPG", "MWG", "VCB", "TCB", "VNM", "SAB", "GVR"):
        assert real not in prompt
    enum = v21.schema()["oneOf"][0]["properties"]["metric"]["enum"]
    assert set(enum) == set(C22_ALLOWED_METRICS)

    seen: list[str] = []

    def respond(system: str, _user: str, _cfg: LLMConfig) -> str:
        seen.append(system)
        return json.dumps({"kind": "formula", "ticker": "AAA", "period": "FY2024", "formula": "equity_total - nci", "unit": "VND"})

    method = MethodC(LLMConfig(provider="mock", model="m"), MockLLMClient(responder=respond), syn, language_version=v21.VERSION)
    res = method.run_question("Q", "Vốn mẹ AAA cuối 2024?", question_date=DATE)
    assert seen == [prompt] and res.output.value == 940e9
    assert res.output.details["c_prompt"]["version"] == v21.PROMPT_VERSION == "c-prompt-2.1.1"
