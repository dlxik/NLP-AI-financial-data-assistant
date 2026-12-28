"""Export TV1 release artifacts for a frozen snapshot.

Outputs (under data/snapshots/<version>/, gitignored):
- b1_raw_<version>.csv            (raw CSV for Method B1)
- d_duckdb_<version>.duckdb        (DuckDB for Method D)
- release_artifacts_<version>.json (sha256/rows manifest; no self-hash inside)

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

from fin_assistant.etl.semantic_adapter import TV1_TO_TV2_ITEM_CODE
from fin_assistant.pipelines.auxiliary import build_duckdb_from_facts
from fin_assistant.semantic.catalog import (
    ITEMS,
    METRICS,
    OFFICIAL_METRICS,
    check_transform,
    parse_transform,
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha256_text_lf(path: Path) -> str:
    # Normalize line endings to LF before hashing (per TV2 audit instruction).
    text = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return sha256_bytes(text)


def file_record(path: Path, *, rows: int | None = None) -> dict:
    rec = {"path": path.name, "bytes": path.stat().st_size, "sha256": sha256(path)}
    if rows is not None:
        rec["rows"] = rows
    return rec


TRANSFORM_DEFINITIONS = {
    "q": "quý đơn lẻ, hoặc số dư cuối quý",
    "ytd": "lũy kế từ đầu năm",
    "ttm": "4 quý gần nhất",
    "yoy": "% so với cùng quý năm trước (t−4)",
    "qoq": "% so với quý liền trước (t−1)",
    "_pp": "chênh lệch điểm %",
    "_delta": "chênh lệch tiền VND",
}

COMMON_POLICY_RULES = ["R10", "R11", "R13", "R14", "T1", "T2", "T3", "T4", "T5", "T8"]

POLICY_RULES_BY_KIND = {
    "flow": ["R1", "R2", "R3", "R7", "T6"],
    "stock": ["R1", "R2", "R3"],
    "ratio_window": ["R1", "R2", "R3", "R7", "T6"],
    "ratio_ttm": ["R2", "R3", "R5", "R6", "R7", "T6"],
    "ratio_stock": ["R2", "R3", "R4"],
}

POLICY_NOTES = {
    "net_revenue": "Ngân hàng không có dòng này; hệ thống hỏi làm rõ, không tự thay bằng chỉ tiêu khác.",
    "equity_parent": "Nếu thiếu dòng trực tiếp thì lấy VCSH − lợi ích CĐ không kiểm soát, cần đủ cả hai.",
    "roe_ttm": "Cách hiểu mặc định của \"ROE\"; tử và mẫu đều thuộc cổ đông mẹ.",
    "roe_total": "Quy ước Gold pilot, không thuộc 14 chỉ số chính thức; không dùng thay roe_ttm.",
    "net_margin": "Tử số là LNST toàn bộ (mã 60), không phải mã 61.",
    "total_liabilities": "v1.0 chỉ áp dụng cho phi tài chính; việc mở cho ngân hàng chưa quyết định.",
    "liabilities_to_equity": "Không phải nợ vay/VCSH; v1.0 chưa hỗ trợ so sánh kỳ.",
}


def policy_rules_for_metric(metric_id: str, metric_kind: str) -> list[str]:
    rules = list(POLICY_RULES_BY_KIND[metric_kind])
    if metric_id == "net_revenue":
        rules.append("R9")
    if metric_id in {"roe_ttm", "roe_total"}:
        rules.append("R4")
    if metric_id == "roa_ttm":
        rules.append("R1")
    # de-dupe while preserving order
    seen = set()
    out = []
    for r in rules:
        if r not in seen:
            out.append(r)
            seen.add(r)
    return out


def allowed_transforms_for_metric(metric) -> list[str]:
    # Candidate specs cover all supported window/change/pp/delta combinations.
    candidates = [
        "q",
        "yoy",
        "qoq",
        "yoy_delta",
        "qoq_delta",
        "yoy_pp",
        "qoq_pp",
        "ytd",
        "ytd_yoy",
        "ytd_yoy_delta",
        "ytd_yoy_pp",
        "ytd_qoq",
        "ttm",
        "ttm_yoy",
        "ttm_qoq",
        "ttm_yoy_delta",
        "ttm_qoq_delta",
        "ttm_yoy_pp",
        "ttm_qoq_pp",
    ]
    allowed = []
    for spec in candidates:
        try:
            t = parse_transform(spec)
            check_transform(metric, t)
        except Exception:
            continue
        allowed.append(spec)
    return allowed


def effective_window_for_metric(metric_id: str) -> str:
    if metric_id in {"roe_ttm", "roe_total", "roa_ttm"}:
        return "ttm"
    return "as_requested"


def export_semantic_schema(out_json: Path, out_csv: Path) -> dict:
    catalog_path = ROOT / "src/fin_assistant/semantic/catalog.py"
    rules_path = ROOT / "configs/rules.v1.json"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))

    tv2_to_tv1 = {v: k for k, v in TV1_TO_TV2_ITEM_CODE.items()}
    out_of_catalog_codes = []
    for tv1_code, tv2_code in sorted(TV1_TO_TV2_ITEM_CODE.items()):
        if tv2_code not in ITEMS:
            out_of_catalog_codes.append(
                {
                    "tv1_item_code": tv1_code,
                    "item_code": tv2_code,
                    "reason": "Present in TV1->TV2 adapter but outside semantic catalog v1.0",
                }
            )

    items = []
    for code, item in sorted(ITEMS.items()):
        items.append(
            {
                "kind": "item",
                "code": code,
                "tv1_item_code": tv2_to_tv1.get(code, ""),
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
        allowed = allowed_transforms_for_metric(m)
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
                "tv1_item_code": tv2_to_tv1.get(m.item_code, "") if m.item_code else "",
                "numerator": m.numerator,
                "denominator": m.denominator,
                "official": m.official,
                "windows": sorted(m.windows),
                "changes": sorted(m.changes),
                "allowed_transforms": allowed,
                "effective_window": effective_window_for_metric(mid),
                "policy_rules": policy_rules_for_metric(mid, m.kind),
                "policy_note": POLICY_NOTES.get(mid, ""),
            }
        )
    payload = {
        "artifact": "semantic_schema_audit_extract",
        "schema_version": "1.1",
        "semantic_version": "1.0",
        "semantic_owner": "TV2 (Cúc)",
        "export_owner": "TV1 (Chi)",
        "source": "src/fin_assistant/semantic/catalog.py",
        "source_sha256": sha256_text_lf(catalog_path),
        "note": (
            "Audit extract generated from code for TV1/TV2/QA cross-check. "
            "Semantic definitions remain owned by TV2; this file is not a semantic policy decision."
        ),
        "spec_refs": [
            "docs/specs/danh-muc-chi-so-de-xuat.md",
            "docs/specs/dac-ta-quy-tac-so-lieu-va-thoi-gian.md",
        ],
        "rules": rules,
        "transform_definitions": TRANSFORM_DEFINITIONS,
        "common_policy_rules": COMMON_POLICY_RULES,
        "out_of_catalog_codes": out_of_catalog_codes,
        "official_metric_ids": list(OFFICIAL_METRICS),
        "items": items,
        "metrics": metrics,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    fieldnames = [
        "kind", "code", "tv1_item_code", "name_vi", "layer", "metric_kind", "item_type", "unit", "groups",
        "item_code", "numerator", "denominator", "official", "windows", "changes",
        "allowed_transforms", "effective_window", "policy_rules", "policy_note",
        "formula_vi", "template_refs",
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in items + metrics:
            r = dict(row)
            for k in ("groups", "windows", "changes", "allowed_transforms", "policy_rules"):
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
            "release_artifacts manifest hash is not embedded inside this JSON (self-hash would be circular); use sidecar .sha256 if needed.",
        ],
    }
    out_manifest = snap_dir / f"release_artifacts_{version}.json"
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    schema = export_semantic_schema(
        ROOT / "data/reference/semantic_schema_audit_v1.json",
        ROOT / "data/reference/semantic_schema_audit_v1.csv",
    )
    manifest["outputs"]["semantic_schema_audit"] = schema
    out_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
