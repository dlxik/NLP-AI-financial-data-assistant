"""Synthetic checks for same-handoff consistency; these are not PDF audits."""

from __future__ import annotations

import json

from scripts.check_tv5_snapshot_internal import check


def fixture_rows():
    base = {
        "ticker": "SYN",
        "statement_type": "BS",
        "fiscal_year": "2024",
        "fiscal_quarter": "1",
        "period_type": "Q",
        "consolidation_scope": "consolidated",
    }
    equity = dict(base, fact_id="eq", item_code="equity_total", value="100.0",
                  source_ref="vci:SYN:2024Q1:BS:bsa78", derived_from="")
    nci = dict(base, fact_id="nci", item_code="nci", value="20.0",
               source_ref="vci:SYN:2024Q1:BS:bsa210", derived_from="")
    parent = dict(base, fact_id="parent", item_code="equity_parent", value="80.0",
                  source_ref="derived:equity_total - nci",
                  derived_from=json.dumps({"formula": "equity_total - nci", "inputs": ["eq", "nci"]}))
    raw_base = {
        "ticker": "SYN", "section": "BS", "fiscal_year": "2024",
        "period_kind": "Q", "length_report": "1",
    }
    raw = [dict(raw_base, raw_field="bsa78", raw_value="100.0"),
           dict(raw_base, raw_field="bsa210", raw_value="20.0")]
    return [equity, nci, parent], raw


def test_all_direct_and_derived_values_match_same_handoff():
    facts, raw = fixture_rows()
    result = check(facts, raw)
    assert result["counts"] == {"derived_match": 1, "direct_match": 2}
    assert result["failing_fact_ids"] == {}


def test_mismatches_are_not_silently_accepted():
    facts, raw = fixture_rows()
    facts[0]["value"] = "99.0"
    result = check(facts, raw)
    assert result["counts"]["direct_value_mismatch"] == 1
    assert result["counts"]["derived_value_mismatch"] == 1
    assert set(result["failing_fact_ids"]["direct_value_mismatch"]) == {"eq"}
