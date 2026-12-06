"""Bộ chạy truy vấn chẩn đoán: truy vấn chuẩn của người gán nhãn → bộ thực thi; cây số học TV4 trên cùng dữ liệu."""

import importlib.util
import math
from pathlib import Path

import pytest

from fin_assistant.method_c import annotator_to_c, evaluate_tree, run_case, run_register
from fin_assistant.method_c.diagnostics import (
    AnnotationError,
    split_contract_metric,
    store_cell_resolver,
    summarize,
    table_cell_resolver,
)
from fin_assistant.pipelines import validate_output_contract

from .conftest import QDATE

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "name, expected",
    [
        ("net_revenue", ("net_revenue", None, None)),
        ("net_revenue_yoy", ("net_revenue", "yoy", "pct")),
        ("gross_margin_qoq_pp", ("gross_margin", "qoq", "pp")),
        ("npat_delta", ("npat", None, "vnd")),
        ("roe_ttm", ("roe_ttm", None, None)),          # "_ttm" là một phần tên chỉ số, không phải hậu tố
        ("margin_yoy_pp", ("margin_yoy_pp", None, None)),  # ngoài danh mục → để bộ chuyển báo lỗi
    ],
)
def test_split_contract_metric(name, expected):
    assert split_contract_metric(name) == expected


def test_annotator_format_conversion():
    assert annotator_to_c({"metric": "net_revenue_yoy", "ticker": "FPT", "period": "FY2024"}) == {
        "kind": "query", "metric": "net_revenue", "ticker": "FPT", "period": "FY2024",
        "change": "yoy", "change_unit": "pct"}
    assert annotator_to_c({"metric": "npat_delta", "change": "qoq", "ticker": "AAA"})["change_unit"] == "vnd"
    assert annotator_to_c({"action": "clarify", "metric": "net_revenue", "candidates": ["period"],
                           "reason": "?"})["kind"] == "clarify"
    full = {"kind": "query", "metric": "npat", "tickers": ["AAA"]}
    assert annotator_to_c(full) == full
    for bad in ({"metric": "npat_delta", "ticker": "AAA"},                       # thiếu change
                {"metric": "net_revenue_yoy", "change": "qoq", "ticker": "AAA"},  # mâu thuẫn
                {"action": "answer_with_number", "metric": "npat"},
                "net_revenue"):
        with pytest.raises(AnnotationError):
            annotator_to_c(bad)


def test_evaluate_tree():
    cells = {"X_a": 10.0, "X_b": 4.0}
    resolve = lambda cid: (cells[cid], f"ref:{cid}")  # noqa: E731
    used = []
    tree = {"op": "divide", "args": [{"op": "input", "cell_id": "X_a"},
                                     {"op": "add", "args": [{"op": "input", "cell_id": "X_b"},
                                                            {"op": "constant", "value": 1}]}]}
    assert evaluate_tree(tree, resolve, used) == 2.0
    assert [u["cell_id"] for u in used] == ["X_a", "X_b"]
    with pytest.raises(ZeroDivisionError):
        evaluate_tree({"op": "divide", "args": [{"op": "constant", "value": 1}, {"op": "constant", "value": 0}]},
                      resolve)
    for bad in ({"op": "pow", "args": []}, {"op": "add", "args": [{"op": "constant", "value": 1}]},
                {"op": "constant", "value": True}, {"op": "constant", "value": math.inf},
                {"op": "input"}, "1+1"):
        with pytest.raises(AnnotationError):
            evaluate_tree(bad, resolve)
    deep = {"op": "constant", "value": 1}
    for _ in range(40):
        deep = {"op": "add", "args": [deep, {"op": "constant", "value": 0}]}
    with pytest.raises(AnnotationError):
        evaluate_tree(deep, resolve)


def _aaa_case(**extra):
    # Biên LN gộp AAA Q3/2024 = 450 / 1500 (tỷ đồng) — truy vấn chuẩn và cây cùng định nghĩa.
    return {"id": "DX_T1", "split": "diagnostic", "origin_split": "dev", "origin_job_id": "C.first_pass.1.X",
            "question": "Biên lợi nhuận gộp quý 3/2024 của AAA?", "question_date": QDATE,
            "status": "annotated", **extra}


def test_run_case_executor_and_tree_on_store_agree(store):
    from fin_assistant.semantic import Period

    resolver_cells = {"AAA_gp": (450e9, "s"), "AAA_rev": (1500e9, "s")}
    run = run_case(_aaa_case(
        canonical_query={"metric": "gross_margin", "ticker": "AAA", "period": "2024Q3"},
        gold_query={"op": "divide", "args": [{"op": "input", "cell_id": "AAA_gp"},
                                             {"op": "input", "cell_id": "AAA_rev"}]}),
        store, cell_resolver=lambda cid: resolver_cells[cid])
    rec = run.record
    assert rec["conversion"]["status"] == "ok" and rec["conversion"]["contract_errors"] == []
    assert rec["executor"]["status"] == "ok" and rec["executor"]["metric"] == "gross_margin"
    assert rec["executor_vs_tree"] == {"comparable": True, "abs_diff": rec["executor_vs_tree"]["abs_diff"],
                                       "agree": True}
    assert run.prediction["question_id"] == "DX_T1" and run.prediction["pipeline"] == "C-diag"
    assert validate_output_contract(run.prediction) == []
    assert "gold" not in str(run.prediction).lower().replace("gold_query", "")  # không mang Gold vào dự đoán
    assert store.lookup("AAA", "IS.GROSS_PROFIT", Period(2024, 3)).value == 450e9


def test_tree_disagreement_is_reported(store):
    run = run_case(_aaa_case(
        canonical_query={"metric": "gross_margin", "ticker": "AAA", "period": "2024Q3"},
        gold_query={"op": "constant", "value": 0.5}), store)
    assert run.record["executor_vs_tree"]["comparable"] and not run.record["executor_vs_tree"]["agree"]


def test_not_expressible_and_annotation_errors_are_recorded(store):
    ne = run_case(_aaa_case(canonical_query={"metric": "gross_margin", "ticker": "AAA", "period": "FY2024",
                                             "change": "yoy", "change_unit": "pct"}), store)
    assert ne.prediction is None
    assert ne.record["conversion"] == {"status": "not_expressible", "category": "custom_arithmetic",
                                       "error": ne.record["conversion"]["error"]}
    bad = run_case(_aaa_case(canonical_query={"metric": "npat_delta", "ticker": "AAA"}), store)
    assert bad.record["conversion"]["status"] == "annotation_error"
    missing = run_case(_aaa_case(), store)
    assert missing.record["conversion"]["status"] == "missing" and missing.record["tree_on_data"]["status"] == "missing"


def test_store_cell_resolver_reads_year_end_cells():
    from fin_assistant.devset import DevStores

    cells = [{"ticker": "FPT", "key": "npat_parent24", "value_vnd": "70", "source_ref": {"document_id": "D"}},
             {"ticker": "FPT", "key": "equity24", "value_vnd": "300", "source_ref": {"document_id": "D"}}]
    store = DevStores(cells).real
    resolve = store_cell_resolver(store, "2026-11-29")
    assert resolve("FPT_npat_parent24")[0] == 70 and resolve("FPT_equity24")[0] == 300
    with pytest.raises(LookupError):
        resolve("FPT_equity23")
    with pytest.raises(AnnotationError):
        resolve("FPT_ebitda24")
    assert table_cell_resolver(cells)("FPT_equity24") == (300.0, "D")
    with pytest.raises(LookupError):
        table_cell_resolver(cells)("HPG_equity24")
    # thiếu ô → cây "không tính được", không làm hỏng cả lượt chạy
    run = run_case({"id": "DX_T2", "gold_query": {"op": "input", "cell_id": "FPT_equity23"},
                    "question_date": "2026-11-29"}, store)
    assert run.record["tree_on_data"]["status"] == "not_computable"


def test_run_register_skips_pending_and_summarises(store):
    cases = [
        {"id": "DX_P", "status": "pending_annotation"},
        _aaa_case(canonical_query={"metric": "gross_margin", "ticker": "AAA", "period": "2024Q3"}),
        {**_aaa_case(), "id": "DX_N", "question_date": None,
         "canonical_query": {"action": "unsupported", "category": "multi_metric", "reason": "2 chỉ số"}},
    ]
    runs = run_register(cases, lambda c: store, default_question_date="2025-02-15")
    assert runs[0].record == {"id": "DX_P", "skipped": "pending_annotation"}
    assert runs[2].record["question_date_source"] == "default"
    s = summarize(runs)
    assert s["cases"] == 3 and s["skipped_pending"] == 1
    assert s["conversion"] == {"ok": 2} and s["executor_status"] == {"not_applicable": 1, "ok": 1}


def test_dev_script_formula_tree():
    spec = importlib.util.spec_from_file_location("run_tv2_dev", ROOT / "scripts/run_tv2_dev.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tree = mod.formula_tree("npat_parent24 / ((equity24 - nci_equity24 + equity23 - nci_equity23) / 2)", "FPT")
    cells = {"FPT_npat_parent24": 30, "FPT_equity24": 120, "FPT_nci_equity24": 20, "FPT_equity23": 110,
             "FPT_nci_equity23": 10}
    assert evaluate_tree(tree, lambda c: (cells[c], "")) == 30 / 100
    with pytest.raises(ValueError):
        mod.formula_tree("a ** b", "FPT")
