"""Ngôn ngữ truy vấn ``c-query-1.0``: nhãn kỳ, phép so sánh, ba loại yêu cầu, phân loại câu không biểu đạt được."""

import pytest

from fin_assistant.method_c import (
    UNSUPPORTED_CATEGORIES,
    CLanguageError,
    json_schema,
    parse_request,
    resolve_period,
)
from fin_assistant.method_c.language import build_transform
from fin_assistant.semantic import METRICS


@pytest.mark.parametrize(
    "metric, label, expected",
    [
        ("net_revenue", "2024Q3", ("2024Q3", "q")),
        ("net_revenue", "FY2024", ("2024Q4", "ytd")),
        ("net_revenue", "9M2024", ("2024Q3", "ytd")),
        ("net_revenue", "6m2024", ("2024Q2", "ytd")),
        ("net_revenue", "TTM@2024-09-30", ("2024Q3", "ttm")),
        ("gross_margin", "FY2023", ("2023Q4", "ytd")),
        ("roe_ttm", "TTM@2024-12-31", ("2024Q4", "q")),
        ("roe_ttm", "FY2024", ("2024Q4", "q")),
        ("total_assets", "2024-06-30", ("2024Q2", "q")),
        ("total_assets", "FY2024", ("2024Q4", "q")),
        ("liabilities_to_equity", "2023-12-31", ("2023Q4", "q")),
        ("npat", "latest", ("latest", "q")),
        ("npat", None, ("latest", "q")),
    ],
)
def test_resolve_period(metric, label, expected):
    assert resolve_period(metric, label) == expected


@pytest.mark.parametrize(
    "metric, label, category",
    [
        ("total_assets", "9M2024", "transform_outside_language"),   # số dư không có lũy kế
        ("total_assets", "TTM@2024-12-31", "transform_outside_language"),
        ("net_revenue", "2024-09-30", "period_outside_language"),   # flow theo ngày: không rõ cửa sổ
        ("total_assets", "2024-08-15", "period_outside_language"),  # ngày giữa quý
        ("net_revenue", "2024H1", "period_outside_language"),
    ],
)
def test_period_outside_language(metric, label, category):
    with pytest.raises(CLanguageError) as exc:
        resolve_period(metric, label)
    assert exc.value.category == category


def test_transform_rules():
    assert build_transform("net_revenue", "q", "yoy", None) == "yoy"
    assert build_transform("net_revenue", "ytd", "yoy", "pct") == "ytd_yoy"
    assert build_transform("net_revenue", "q", "qoq", "vnd") == "qoq_delta"
    assert build_transform("gross_margin", "q", "yoy", None) == "yoy_pp"      # tỷ lệ → điểm %
    assert build_transform("gross_margin", "ytd", None, None) == "ytd"
    with pytest.raises(CLanguageError) as exc:  # % thay đổi của tỷ lệ (Dev D203)
        build_transform("gross_margin", "ytd", "yoy", "pct")
    assert exc.value.category == "custom_arithmetic"
    with pytest.raises(CLanguageError) as exc:
        build_transform("net_revenue", "ytd", "qoq", None)
    assert exc.value.category == "transform_outside_language"
    with pytest.raises(CLanguageError):
        build_transform("liabilities_to_equity", "q", "yoy", None)
    with pytest.raises(CLanguageError):
        build_transform("net_revenue", "q", None, "pct")
    with pytest.raises(CLanguageError):
        build_transform("net_revenue", "q", "yoy", "pp")


def test_query_request():
    req = parse_request({"kind": "query", "op": "lookup", "metric": "net_revenue", "tickers": ["fpt"],
                         "period": "FY2024", "change": "yoy"}, as_of="2026-11-29")
    q = req.query
    assert req.kind == "query"
    assert (q.op, q.metric, q.tickers, q.period, q.transform, q.as_of) == (
        "lookup", "net_revenue", ("FPT",), "2024Q4", "ytd_yoy", "2026-11-29")


def test_defaults_and_nulls_are_tolerated():
    req = parse_request({"op": "lookup", "metric": "npat", "ticker": "AAA", "order": "desc", "top_n": None,
                         "cmp": None, "threshold": None, "change": None, "universe": None})
    assert req.query.tickers == ("AAA",) and req.query.transform is None


def test_rank_and_screen():
    rank = parse_request({"kind": "query", "op": "rank", "metric": "roe_ttm", "universe": "bank",
                          "period": "latest", "order": "asc", "top_n": 2}).query
    assert (rank.universe, rank.order, rank.top_n) == ("bank", "asc", 2)
    screen = parse_request({"kind": "query", "op": "screen", "metric": "net_revenue", "universe": "all",
                            "period": "2024Q3", "change": "yoy", "cmp": ">", "threshold": 0.2}).query
    assert (screen.cmp, screen.threshold, screen.transform) == (">", 0.2, "yoy")
    with pytest.raises(CLanguageError):
        parse_request({"kind": "query", "op": "screen", "metric": "npat", "universe": "all", "cmp": ">"})
    with pytest.raises(CLanguageError):
        parse_request({"kind": "query", "op": "lookup", "metric": "npat", "tickers": ["AAA"], "top_n": 3})
    with pytest.raises(CLanguageError):  # vừa tickers vừa universe
        parse_request({"kind": "query", "metric": "npat", "tickers": ["AAA"], "universe": "bank"}).query


def test_legacy_query_json_still_accepted():
    req = parse_request({"op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3",
                         "transform": "ytd"}, as_of="2025-02-15")
    assert req.query.transform == "ytd" and req.query.as_of == "2025-02-15"
    with pytest.raises(CLanguageError) as exc:
        parse_request({"op": "lookup", "metric": "ebitda", "tickers": ["AAA"], "transform": None})
    assert exc.value.category == "metric_outside_catalog"


@pytest.mark.parametrize(
    "obj, category",
    [
        ({"kind": "query", "metric": "ebitda", "tickers": ["AAA"]}, "metric_outside_catalog"),
        ({"kind": "query", "metric": "npat", "tickers": ["AAA"], "formula": "a/b"}, "malformed"),
        ({"kind": "query", "op": "average", "metric": "npat", "tickers": ["AAA"]}, "operation_outside_language"),
        ({"kind": "query", "metric": "npat", "universe": "steel"}, "out_of_scope_entity"),
        ({"kind": "answer"}, "malformed"),
        ([], "malformed"),
    ],
)
def test_invalid_requests_are_categorised(obj, category):
    with pytest.raises(CLanguageError) as exc:
        parse_request(obj)
    assert exc.value.category == category


def test_clarify_request():
    req = parse_request({"kind": "clarify", "metric": "net_revenue", "ticker": "aaa",
                         "candidates": ["2024Q4", "FY2024"], "reason": "Quý IV hay cả năm?"})
    assert req.kind == "clarify" and req.candidates == ("2024Q4", "FY2024") and req.tickers == ("AAA",)
    for cands in (["absolute_VND", "relative_ratio"], ["period"], ["gross_margin", "net_margin"]):
        parse_request({"kind": "clarify", "metric": "net_revenue", "candidates": cands, "reason": "?"})
    with pytest.raises(CLanguageError):
        parse_request({"kind": "clarify", "metric": "net_revenue", "candidates": ["ý bạn là gì"], "reason": "?"})
    with pytest.raises(CLanguageError):
        parse_request({"kind": "clarify", "metric": "net_revenue", "candidates": [], "reason": "?"})
    with pytest.raises(CLanguageError):
        parse_request({"kind": "clarify", "metric": "net_revenue", "candidates": ["FY2024"]})  # thiếu reason


def test_unsupported_request():
    req = parse_request({"kind": "unsupported", "category": "multi_metric", "reason": "hai chỉ số"})
    assert (req.kind, req.category, req.query) == ("unsupported", "multi_metric", None)
    with pytest.raises(CLanguageError):
        parse_request({"kind": "unsupported", "category": "too_hard", "reason": "?"})


def test_schema_lists_catalog_and_categories():
    schema = json_schema()
    query_schema, clarify_schema, unsupported_schema = schema["oneOf"]
    assert set(query_schema["properties"]["metric"]["enum"]) == set(METRICS)
    assert set(unsupported_schema["properties"]["category"]["enum"]) == set(UNSUPPORTED_CATEGORIES)
    assert clarify_schema["properties"]["kind"]["const"] == "clarify"
