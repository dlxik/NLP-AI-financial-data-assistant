"""Post-hoc regression checks using public synthetic data only."""
import pytest
from fin_assistant.method_c import CLanguageError, run_offline
from fin_assistant.method_c.v21 import parse, VERSION
from fin_assistant.pipelines.contract import validate_output_contract


def request(formula, period="2024Q3"):
    return dict(kind="formula", ticker="AAA", period=period, formula=formula)


def run(store, formula, period="2024Q3", date="2025-02-15"):
    out = run_offline(store, request(formula, period), question="Ví dụ tổng hợp", question_id="SYN-21",
                      question_date=date, language_version=VERSION)
    assert not validate_output_contract(out)
    return out


@pytest.mark.parametrize("formula,value,unit,n_cells", [
    ("gross_profit / (net_revenue - gross_profit)", 450/1050, "ratio", 2),
    ("net_revenue - gross_profit - npat", 890e9, "VND", 3),
    ("avg(gross_profit, gross_profit@2023Q3)", 405e9, "VND", 2),
    ("gross_profit / net_revenue - gross_profit@2023Q3 / net_revenue@2023Q3", 0, "pp", 4),
])
def test_calculation_and_provenance(store, formula, value, unit, n_cells):
    out = run(store, formula)
    assert out.value == pytest.approx(value) and out.unit == unit
    assert (out.ticker, out.period) == ("AAA","2024Q3")
    assert len(out.inputs) == n_cells and all(ref.source_ref for ref in out.inputs)


@pytest.mark.parametrize("formula", ["a + b", "net_revenue ** gross_profit", "sum(net_revenue)",
                                     "avg(npat)", "1 + npat", "net_revenue@FY2023"])
def test_invalid_formula(formula):
    with pytest.raises(CLanguageError):
        parse(request(formula))


def test_invalid_units_and_zero(store):
    for formula,code in [("net_revenue + gross_margin","metric_not_applicable"),
                         ("net_revenue / (gross_profit - gross_profit)","denominator_near_zero")]:
        out = run(store,formula)
        assert out.value is None and out.warnings[-1].code.value == code


def test_unpublished_operand(store):
    out = run(store,"gross_profit - gross_profit@2023Q3", date="2023-11-15")
    assert out.status.value == "missing_data" and out.value is None
