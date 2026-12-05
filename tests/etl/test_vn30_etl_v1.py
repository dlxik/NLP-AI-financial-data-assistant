"""Unit and integration tests for Phase 2 VN30 ETL pipeline (Snapshot v1.0)."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

import pandas as pd
import pytest

from fin_assistant.etl.pilot_etl import _sha256_file, load_vn30_reference
from fin_assistant.etl.schema import validate_fact_dataframe
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.etl.vn30_etl import (
    WIDE_VALUE_COLUMNS,
    audit_vn30_snapshot,
    build_raw_vci_dataframe,
    build_vn30_long_dataframe,
    build_wide_dataframe,
    export_vn30_snapshot,
    get_eligible_vn30_tickers,
    infer_vci_version,
)
from fin_assistant.semantic.api import get_metric, rank
from fin_assistant.semantic.result import Status, WarnCode

ROOT = Path(__file__).resolve().parents[2]


def _make_mock_vci_bundle(tickers: list[tuple[str, str]]) -> dict[str, dict[str, dict]]:
    """Build minimal deterministic mock VCI JSON bundle covering 2023Q4..2024Q4 + FY2024."""
    bundle: dict[str, dict[str, dict]] = {}
    q_specs = [
        (2023, 4, "2024-03-15T00:00:00"),
        (2024, 1, "2024-04-25T00:00:00"),
        (2024, 2, "2024-08-20T00:00:00"),
        (2024, 3, "2024-10-28T00:00:00"),
        (2024, 4, "2025-03-20T00:00:00"),
    ]
    for ticker, group in tickers:
        if group == "non_financial":
            q_is = [
                {
                    "yearReport": y,
                    "lengthReport": q,
                    "publicDate": pub,
                    "isa3": 10_000e9,
                    "isa5": 3_000e9,
                    "isa20": 1_200e9,
                    "isa22": 1_000e9,
                }
                for y, q, pub in q_specs
            ]
            y_is = [
                {
                    "yearReport": 2024,
                    "lengthReport": 5,
                    "publicDate": "2025-03-20T00:00:00",
                    "isa3": 40_000e9,
                    "isa5": 12_000e9,
                    "isa20": 4_800e9,
                    "isa22": 4_000e9,
                }
            ]
            q_bs = [
                {
                    "yearReport": y,
                    "lengthReport": q,
                    "publicDate": pub,
                    "bsa53": 50_000e9,
                    "bsa54": 25_000e9,
                    "bsa78": 25_000e9,
                    "bsa210": 5_000e9,
                }
                for y, q, pub in q_specs
            ]
        else:
            q_is = [
                {
                    "yearReport": y,
                    "lengthReport": q,
                    "publicDate": pub,
                    "isb25": 20_000e9,
                    "isb27": 12_000e9,
                    "isb38": 15_000e9,
                    "isa20": 5_000e9,
                    "isa22": 4_900e9,
                }
                for y, q, pub in q_specs
            ]
            y_is = [
                {
                    "yearReport": 2024,
                    "lengthReport": 5,
                    "publicDate": "2025-03-25T00:00:00",
                    "isb25": 80_000e9,
                    "isb27": 48_000e9,
                    "isb38": 60_000e9,
                    "isa20": 20_000e9,
                    "isa22": 19_600e9,
                }
            ]
            q_bs = [
                {
                    "yearReport": y,
                    "lengthReport": q,
                    "publicDate": pub,
                    "bsa53": 1_000_000e9,
                    "bsa54": 850_000e9,
                    "bsa78": 150_000e9,
                    "bsa210": 1_000e9,
                }
                for y, q, pub in q_specs
            ]

        q_cf = [
            {
                "yearReport": y,
                "lengthReport": q,
                "publicDate": pub,
                "cfa18": 2_000e9,
                "cfa26": -500e9,
                "cfa34": -300e9,
            }
            for y, q, pub in q_specs
        ]
        # Give FPT a later CF publicDate on 2024Q3 to test conservative max(as_of_date) in wide table.
        if ticker == "FPT":
            q_cf[3]["publicDate"] = "2024-11-02T00:00:00"

        y_cf = [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "publicDate": "2025-03-20T00:00:00",
                "cfa18": 8_000e9,
                "cfa26": -2_000e9,
                "cfa34": -1_200e9,
            }
        ]
        bundle[ticker] = {
            "IS": {"quarters": q_is, "years": y_is},
            "BS": {"quarters": q_bs, "years": []},
            "CF": {"quarters": q_cf, "years": y_cf},
        }
    return bundle


def test_version_inference_rules() -> None:
    from datetime import date

    assert infer_vci_version(period_type="FY", fiscal_year=2024, fiscal_quarter=0, public_date=date(2025, 3, 20)) == (
        "audited",
        False,
    )
    assert infer_vci_version(period_type="Q", fiscal_year=2024, fiscal_quarter=1, public_date=date(2024, 4, 25)) == (
        "original",
        False,
    )
    assert infer_vci_version(period_type="Q", fiscal_year=2024, fiscal_quarter=2, public_date=date(2024, 8, 20)) == (
        "reviewed",
        False,
    )
    assert infer_vci_version(period_type="Q", fiscal_year=2024, fiscal_quarter=4, public_date=date(2025, 3, 20)) == (
        "audited",
        False,
    )
    assert infer_vci_version(period_type="Q", fiscal_year=2023, fiscal_quarter=3, public_date=date(2024, 9, 20)) == (
        "restated",
        True,
    )


def test_vn30_etl_long_wide_raw_and_semantic_layer_roundtrip() -> None:
    vn30_df = load_vn30_reference(ROOT / "data/reference/vn30_constituents_2026-11-27.csv")
    subset_vn30 = vn30_df[vn30_df["ticker"].isin(["FPT", "VCB"])].copy()
    eligible = get_eligible_vn30_tickers(subset_vn30)
    assert eligible == [("FPT", "non_financial"), ("VCB", "bank")]

    bundle = _make_mock_vci_bundle(eligible)
    long_df = build_vn30_long_dataframe(subset_vn30, bundle, ingested_at="2026-12-05T00:00:00Z")
    assert validate_fact_dataframe(long_df) == []
    assert set(long_df["statement_type"]) == {"IS", "BS", "CF"}
    # Bank must never contain net_revenue
    assert long_df[(long_df["entity_group"] == "bank") & (long_df["item_code"] == "net_revenue")].empty

    # Verify derived equity_parent = equity_total - nci
    fpt_eq_parent = long_df[
        (long_df["ticker"] == "FPT")
        & (long_df["item_code"] == "equity_parent")
        & (long_df["fiscal_year"] == 2024)
        & (long_df["fiscal_quarter"] == 4)
    ]
    assert float(fpt_eq_parent["value"].iloc[0]) == pytest.approx(20_000e9)
    assert "equity_total - nci" in fpt_eq_parent["derived_from"].iloc[0]

    # Build wide format and check invariants
    wide_df = build_wide_dataframe(long_df)
    assert set(WIDE_VALUE_COLUMNS) <= set(wide_df.columns)
    assert wide_df.loc[wide_df["entity_group"] == "bank", "net_revenue"].isna().all()
    fpt_24q3_wide = wide_df[(wide_df["ticker"] == "FPT") & (wide_df["period_label"] == "2024Q3")]
    assert fpt_24q3_wide["as_of_date"].iloc[0] == "2024-11-02"  # max across IS/BS (10-28) and CF (11-02)

    # Raw CSV export
    raw_df = build_raw_vci_dataframe(eligible, bundle)
    assert not raw_df.empty
    assert {"raw_field", "raw_value", "public_date"} <= set(raw_df.columns)

    # Export to temp dir and validate manifest + audit
    with tempfile.TemporaryDirectory() as tmp:
        out = export_vn30_snapshot(
            long_df,
            wide_df,
            raw_df,
            subset_vn30,
            output_dir=Path(tmp),
            public_manifest_path=None,
        )
        manifest = out["manifest"]
        assert len(manifest["data_files"]) == 5
        assert manifest["audit"]["quality_checks"]["non_financial_bs_imbalance_gt_1vnd"] == 0
        assert manifest["audit"]["quality_checks"]["bank_wide_non_null_net_revenue"] == 0

    # Adapter -> FactStore -> Semantic Layer metrics
    store = build_fact_store(long_df, subset_vn30)
    fpt_roe = get_metric(store, "roe_ttm", "FPT", "2024Q4", as_of="2025-04-01")
    assert fpt_roe.status is Status.OK
    assert fpt_roe.value == pytest.approx(4_000e9 / 20_000e9)

    fpt_gm = get_metric(store, "gross_margin", "FPT", "2024Q4", as_of="2025-04-01")
    assert fpt_gm.status is Status.OK
    assert fpt_gm.value == pytest.approx(0.3)

    vcb_rev = get_metric(store, "net_revenue", "VCB", "2024Q4", as_of="2025-04-01")
    assert vcb_rev.status is Status.NEEDS_CLARIFICATION
    assert WarnCode.BANK_NO_NET_REVENUE in vcb_rev.warning_codes

    rk = rank(store, "roe_ttm", ["FPT", "VCB"], "2024Q4", as_of="2025-04-01")
    assert rk.status is Status.OK
    assert [r.ticker for r in rk.rows] == ["FPT", "VCB"]


def test_public_snapshot_v1_0_manifest_consistency() -> None:
    manifest_path = ROOT / "data/reference/snapshot_v1.0_manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["snapshot_version"] == "v1.0"
    assert manifest["audit"]["ticker_count"] == 26
    assert manifest["audit"]["all_tickers_complete_2020_2026Q3"] is True
    assert manifest["audit"]["quality_checks"]["non_financial_bs_imbalance_gt_1vnd"] == 0
    assert manifest["audit"]["quality_checks"]["bank_wide_non_null_net_revenue"] == 0

    # When local gitignored Snapshot v1.0 files exist on developer machine, verify SHA-256 & FactStore load.
    local_dir = ROOT / "data/snapshots/v1.0"
    long_csv = local_dir / "fact_financials_vn30_v1.0.csv"
    if long_csv.exists():
        for entry in manifest["data_files"]:
            fpath = local_dir / entry["path"]
            assert fpath.exists()
            assert _sha256_file(fpath) == entry["sha256"]
        vn30_df = load_vn30_reference(ROOT / "data/reference/vn30_constituents_2026-11-27.csv")
        long_df = pd.read_csv(long_csv)
        store = build_fact_store(long_df, vn30_df)
        assert len(store.tickers()) == 26
