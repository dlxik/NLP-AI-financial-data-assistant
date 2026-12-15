"""Synthetic Dev regressions for the post-hoc build. No sealed questions."""
import json
import pytest
from fin_assistant.method_c import MethodC, run_offline
from fin_assistant.pipelines import LLMConfig, MockLLMClient, validate_output_contract
from fin_assistant.pipelines.methods import _business_errors

DATE = "2025-02-15"
VERSION = "c-query-2.0"


def run(store, obj):
    result = run_offline(store, obj, question="Kiểm thử AAA quý 3/2024", question_date=DATE,
                         question_id="SYN", language_version=VERSION)
    assert validate_output_contract(result) == []
    return result


def operand(metric, period="2024Q3"):
    return {"metric": metric, "period": period}


def composition(left, right, operation):
    return {"kind":"compose", "ticker":"AAA", "operation":operation, "left":left, "right":right}


def test_two_periods_through_model_entry(store):
    obj = composition(operand("gross_profit"), operand("gross_profit","2023Q3"), "subtract")
    model = MethodC(LLMConfig(provider="mock",model="fixture"), MockLLMClient(responder=lambda *_: json.dumps(obj)),
                    store, language_version=VERSION)
    res = model.run_question("SYN", "Chênh lệch lợi nhuận gộp của AAA?", question_date=DATE)
    assert res.is_valid and res.output.value == 90_000_000_000
    assert len(res.output.inputs) == 2
    assert res.output.details["c_versions"]["language"] == VERSION


def test_two_metrics_and_unit_guard(store):
    res = run(store, composition(operand("gross_profit"),operand("net_revenue"),"divide"))
    assert res.value == pytest.approx(0.3)
    res = run(store, composition(operand("gross_margin"),operand("net_revenue"),"subtract"))
    assert res.value is None and res.warnings[-1].ticker=="AAA"
    assert res.warnings[-1].period and res.warnings[-1].item_code=="net_revenue"


def test_screen_then_rank(store):
    res = run(store, dict(kind="screen_rank",metric="net_revenue",period="2024Q3",
                          tickers=["AAA","EEE"],cmp=">",threshold=0,order="desc",top_n=1))
    assert [r.ticker for r in res.rows]==["AAA"]


def test_clarify_context(store):
    res = run(store,dict(kind="clarify", metric="roe_ttm", candidates=["roe_total","roe_ttm"],
                         reason="Chọn phạm vi vốn chủ?"))
    assert (res.ticker,res.period)==("AAA","2024Q3")


def test_business_checks():
    p = dict(status="ok",metric="net_revenue",ticker="BANK",period="FY2024",unit="ratio")
    assert len(_business_errors(p,{"BANK"}))==2


def test_zero_denominator(facts_df):
    from tests.semantic.conftest import companies_df
    from fin_assistant.semantic.store import FactStore
    facts = facts_df.copy()
    facts.loc[(facts.ticker == "AAA") & (facts.item_code == "IS.GROSS_PROFIT"), "value"] = 0
    res = run(FactStore(facts, companies_df()), composition(operand("net_revenue"), operand("gross_profit"), "divide"))
    assert res.value is None
    assert res.warnings[-1].code.value == "denominator_near_zero"
    assert res.warnings[-1].item_code == "gross_profit"


def test_future_input_cannot_complete_a_composition(store):
    res = run(store, composition(operand("net_revenue", "2026Q4"), operand("net_revenue"), "subtract"))
    assert res.value is None and res.status.value == "missing_data"
    assert res.warnings and res.warnings[0].ticker == "AAA"


def test_wide_visibility_and_same_date_priority():
    import pandas as pd
    from fin_assistant.pipelines.wide_table import normalize_wide_dataframe
    common = dict(ticker="AAA", period="2024Q3", period_type="Q", scope="consolidated")
    rows = pd.DataFrame([dict(common,as_of_date=d,report_version=v,npat=n) for d,v,n in [
        ("2024-12-15","audited",30), ("2024-11-01","original",10), ("2024-12-15","reviewed",20)]])
    assert normalize_wide_dataframe(rows,as_of="2024-11-05").npat.tolist()==[10]
    assert normalize_wide_dataframe(rows,as_of="2024-12-15").npat.tolist()==[30]
