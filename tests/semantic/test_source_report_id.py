"""Truyền ``source_report_id`` (mã báo cáo gốc của TV1) tới ``InputRef`` và Output Contract — Demo truy vết M5.

Cột là tùy chọn: dữ liệu không có cột phải cho đầu ra **đúng hình dạng cũ** (không có khóa mới), để
bản đóng băng GĐ3 và mọi so sánh trên dữ liệu giả lập không đổi.
"""

from __future__ import annotations

import pandas as pd

from fin_assistant.b0.output import answer_contract
from fin_assistant.b0.system import B0System
from fin_assistant.etl.pilot_snapshot import ROOT, load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store, to_fact_store_facts
from fin_assistant.method_c.pipeline import run_offline
from fin_assistant.pipelines.adapters import _convert_inputs
from fin_assistant.pipelines.contract import InputRef, validate_output_contract
from fin_assistant.semantic import FactStore, get_metric
from tests.semantic.conftest import companies_df

QDATE = "2025-02-15"


def _with_report_ids(facts_df: pd.DataFrame) -> pd.DataFrame:
    df = facts_df.copy()
    df["source_report_id"] = (df["ticker"] + "_" + df["fiscal_year"].astype(str) + "Q"
                              + df["fiscal_quarter"].astype(str) + "_CONSOL_V" + df["report_version"].astype(str))
    return df


def test_input_ref_carries_report_id_when_present(facts_df):
    store = FactStore(_with_report_ids(facts_df), companies_df())
    res = get_metric(store, "net_revenue", "AAA", "2024Q3", transform="yoy", as_of=QDATE)
    ids = sorted(i.source_report_id for i in res.inputs)
    assert ids == ["AAA_2023Q3_CONSOL_V1", "AAA_2024Q3_CONSOL_V1"]
    assert all(d["source_report_id"] for d in res.to_dict()["inputs"])


def test_restated_input_points_to_the_version_actually_used(facts_df):
    store = FactStore(_with_report_ids(facts_df), companies_df())
    res = get_metric(store, "net_revenue", "EEE", "2023Q3", as_of=QDATE)
    assert [i.source_report_id for i in res.inputs] == ["EEE_2023Q3_CONSOL_V2"]


def test_shape_unchanged_without_column(store):
    res = get_metric(store, "net_revenue", "AAA", "2024Q3", transform="yoy", as_of=QDATE)
    assert all(i.source_report_id is None for i in res.inputs)
    assert all("source_report_id" not in d for d in res.to_dict()["inputs"])
    out = run_offline(store, {"kind": "query", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"],
                              "period": "2024Q3"}, question="x", question_id="x", question_date=QDATE).to_dict()
    assert all("source_report_id" not in d for d in out["inputs"])


def test_b0_and_c_outputs_expose_report_id(facts_df):
    store = FactStore(_with_report_ids(facts_df), companies_df())
    c = run_offline(store, {"kind": "query", "op": "lookup", "metric": "roe_ttm", "tickers": ["AAA"],
                            "period": "TTM@2024-12-31"}, question="x", question_id="x", question_date=QDATE).to_dict()
    b0 = answer_contract(B0System(store), "ROE 4 quý gần nhất của AAA tại quý 4/2024?", question_id="y",
                         question_date=QDATE).to_dict()
    for out in (c, b0):
        assert validate_output_contract(out) == []
        assert out["inputs"] and all(i["source_report_id"].startswith("AAA_") for i in out["inputs"])
    assert [i["source_report_id"] for i in c["inputs"]] == [i["source_report_id"] for i in b0["inputs"]]


def test_tv1_table_report_id_survives_adapter():
    """Bảng ``fact_financials`` thật của TV1 (bằng chứng TV4) → FactStore → Output Contract."""
    _, _, vn30 = load_reference_tables()
    facts = pd.read_csv(ROOT / "data/reference/tv4_evidence_fact_financials_v0.1.csv")
    assert "source_report_id" in to_fact_store_facts(facts).columns
    store = build_fact_store(facts, vn30)
    out = run_offline(store, {"kind": "query", "op": "lookup", "metric": "net_revenue", "tickers": ["FPT"],
                              "period": "2024Q4"}, question="x", question_id="x", question_date="2026-11-22").to_dict()
    assert out["status"] == "ok"
    expected = set(facts.loc[(facts.ticker == "FPT") & (facts.item_code == "net_revenue"), "source_report_id"])
    assert out["inputs"] and {i["source_report_id"] for i in out["inputs"]} <= expected


def test_contract_input_ref_round_trip():
    base = {"item_code": "IS.NET_REVENUE", "ticker": "AAA", "period": "2024Q3", "value": 1.0, "unit": "VND",
            "source_ref": "ref"}
    assert "source_report_id" not in InputRef.from_dict(base).to_dict()
    assert "source_report_id" not in InputRef.from_dict({**base, "source_report_id": "  "}).to_dict()
    ref = InputRef.from_dict({**base, "source_report_id": "AAA_2024Q3_CONSOL_ORIGINAL"})
    assert ref.to_dict()["source_report_id"] == "AAA_2024Q3_CONSOL_ORIGINAL"
    assert InputRef.from_dict(ref.to_dict()) == ref


def test_ab_adapter_passes_report_id_through(facts_df):
    store = FactStore(_with_report_ids(facts_df), companies_df())
    raw = get_metric(store, "net_revenue", "AAA", "2024Q3", as_of=QDATE).to_dict()["inputs"]
    assert [i.source_report_id for i in _convert_inputs(raw)] == ["AAA_2024Q3_CONSOL_V1"]
