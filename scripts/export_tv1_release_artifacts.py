"""Export TV1 release artifacts for a frozen snapshot.

Outputs (under data/snapshots/<version>/, gitignored):
- b1_raw_<version>.csv            (raw CSV for Method B1)
- d_duckdb_<version>.duckdb        (DuckDB for Method D)
- release_artifacts_<version>.json (sha256/rows manifest)

Also exports semantic schema audit extracts (tracked, for TV2/QA audit):
- data/reference/semantic_schema_audit_v1.json
- data/reference/semantic_schema_audit_v1.csv

Usage:
  python scripts/export_tv1_release_artifacts.py --version v3.0
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.pipelines.auxiliary import build_duckdb_from_facts
from fin_assistant.semantic.catalog import ITEMS, METRICS, OFFICIAL_METRICS


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_record(path: Path, *, rows: int | None = None) -> dict:
    rec = {"path": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}
    if rows is not None:
        rec["rows"] = rows
    return rec


def export_semantic_schema(out_json: Path, out_csv: Path) -> dict:
    items = []
    for code, item in sorted(ITEMS.items()):
        items.append(
            {
                "kind": "item",
                "code": code,
                "name_vi": item.name_vi,
                "item_type": item.item_type,
                "unit": item.unit,
                "groups": sorted(item.groups),
                "template_refs": item.template_refs,
                "official": None,
                "formula_vi": None,
                "numerator": None,
                "denominator": None,
            }
        )
    metrics = []
    for mid, m in sorted(METRICS.items()):
        metrics.append(
            {
                "kind": "metric",
                "code": mid,
                "name_vi": m.name_vi,
                "layer": m.layer,
                "metric_kind": m.kind,
                "groups": sorted(m.groups),
                "unit": m.unit,
                "formula_vi": m.formula_vi,
                "item_code": m.item_code,
                "numerator": m.numerator,
                "denominator": m.denominator,
                "official": m.official,
                "windows": sorted(m.windows),
                "changes": sorted(m.changes),
            }
        )
    payload = {
        "artifact": "semantic_schema_audit_extract",
        "source": "src/fin_assistant/semantic/catalog.py",
        "note": (
            "Audit extract generated from code for TV1/TV2/QA cross-check. "
            "Semantic definitions remain owned by TV2; this file is not a semantic policy decision."
        ),
        "official_metric_ids": list(OFFICIAL_METRICS),
        "items": items,
        "metrics": metrics,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    fieldnames = [
        "kind", "code", "name_vi", "layer", "metric_kind", "item_type", "unit", "groups",
        "item_code", "numerator", "denominator", "official", "windows", "changes",
        "formula_vi", "template_refs",
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in items + metrics:
            r = dict(row)
            for k in ("groups", "windows", "changes"):
                if isinstance(r.get(k), list):
                    r[k] = "|".join(r[k])
            if isinstance(r.get("template_refs"), dict):
                r["template_refs"] = json.dumps(r["template_refs"], ensure_ascii=False)
            for k in fieldnames:
                r.setdefault(k, "")
            w.writerow({k: r.get(k, "") for k in fieldnames})
    return {"json": file_record(out_json), "csv": file_record(out_csv), "items": len(items), "metrics": len(metrics)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v3.0")
    ap.add_argument("--snapshot-dir", default=None, help="Override snapshot dir (default: data/snapshots/<version>)")
    ap.add_argument("--skip-duckdb", action="store_true")
    args = ap.parse_args()

    version = args.version
    snap_dir = Path(args.snapshot_dir) if args.snapshot_dir else ROOT / "data/snapshots" / version
    snap_dir.mkdir(parents=True, exist_ok=True)

    raw_name = f"raw_statements_{version}.csv"
    fact_name = f"fact_financials_vn30_{version}.csv"
    wide_name = f"fact_financials_wide_{version}.csv"
    raw_path = snap_dir / raw_name
    fact_path = snap_dir / fact_name
    wide_path = snap_dir / wide_name
    for p in (raw_path, fact_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing required snapshot file: {p}")

    b1_path = snap_dir / f"b1_raw_{version}.csv"
    shutil.copyfile(raw_path, b1_path)

    companies_path = ROOT / "data/reference/vn30_constituents_2026-11-27.csv"
    if not companies_path.exists():
        raise FileNotFoundError(f"Missing companies reference: {companies_path}")
    companies_df = pd.read_csv(companies_path)

    duckdb_path = snap_dir / f"d_duckdb_{version}.duckdb"
    duckdb_record = None
    if not args.skip_duckdb:
        facts = pd.read_csv(fact_path, dtype={"value": "int64"})
        build_duckdb_from_facts(facts, companies_df, duckdb_path)
        con_rows = None
        try:
            import duckdb

            con = duckdb.connect(str(duckdb_path), read_only=True)
            con_rows = {
                "fact_financials": int(con.execute("select count(*) from fact_financials").fetchone()[0]),
                "companies": int(con.execute("select count(*) from companies").fetchone()[0]),
            }
            con.close()
        except Exception:
            con_rows = None
        duckdb_record = file_record(duckdb_path)
        if con_rows:
            duckdb_record["tables"] = con_rows

    manifest = {
        "artifact": "tv1_release_artifacts",
        "version": version,
        "snapshot_dir": str(snap_dir.relative_to(ROOT)).replace("\\", "/"),
        "purpose": {
            "b1_raw_csv": "Raw CSV input for Method B1 (LLM + raw CSV).",
            "duckdb": "DuckDB file for Method D (Text-to-SQL).",
            "semantic_schema_audit": "Audit extract of semantic schema from code; TV2 owns semantic definitions.",
        },
        "inputs": {
            "raw_statements": file_record(raw_path, rows=len(pd.read_csv(raw_path))),
            "fact_financials": file_record(fact_path, rows=len(pd.read_csv(fact_path))),
            "fact_financials_wide": file_record(wide_path, rows=len(pd.read_csv(wide_path))) if wide_path.exists() else None,
        },
        "outputs": {
            "b1_raw_csv": file_record(b1_path, rows=len(pd.read_csv(b1_path))),
            "duckdb": duckdb_record,
        },
        "notes": [
            "Data files under data/snapshots are gitignored (licensing/source policy).",
            "DuckDB is regenerated from the frozen fact_financials CSV; do not use it to modify Gold/Snapshot.",
            "For Method D, pass this .duckdb path as duckdb_path; SQL is read-only in the runner.",
        ],
    }
    out_manifest = snap_dir / f"release_artifacts_{version}.json"
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest["outputs"]["release_manifest"] = file_record(out_manifest)

    schema = export_semantic_schema(
        ROOT / "data/reference/semantic_schema_audit_v1.json",
        ROOT / "data/reference/semantic_schema_audit_v1.csv",
    )
    manifest["outputs"]["semantic_schema_audit"] = schema
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
