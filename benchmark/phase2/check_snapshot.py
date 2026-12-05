"""Compare the 80 public PDF cells with directly reported snapshot values."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

ITEMS = {
    "assets": "total_assets", "liabilities": "total_liabilities", "equity": "equity_total",
    "nci_equity": "nci", "revenue": "net_revenue", "gross_profit": "gross_profit",
    "npat": "net_income_total", "npat_parent": "net_income_parent",
    "bank_nii": "net_interest_income", "bank_toi": "total_operating_income",
}


def compare(cells, records, cutoff, *, include_source_rows=False):
    lookup = defaultdict(list)
    for row in records:
        if row["consolidation_scope"] != "consolidated" or row["unit"] != "VND":
            continue
        if row["period_type"] == "Q" and row["fiscal_quarter"] == "4" and row["item_type"] == "stock":
            period = row["period_end"]
        elif row["period_type"] in {"FY", "YTD"} and row["item_type"] == "flow":
            if row["period_type"] == "YTD" and row["fiscal_quarter"] != "4":
                continue
            if row["period_start"] != row["fiscal_year"] + "-01-01" or row["period_end"] != row["fiscal_year"] + "-12-31":
                continue
            period = "FY" + row["fiscal_year"]
        else:
            continue
        lookup[row["ticker"], row["item_code"], period].append(row)

    results = []
    for cell in cells:
        rows = lookup[cell["ticker"], ITEMS[cell["key"][:-2]], cell["period"]]
        available = [r for r in rows if date.fromisoformat(r["as_of_date"]) <= cutoff]
        if available:
            latest = max(r["as_of_date"] for r in available)
            values = {Decimal(r["value"]) for r in available if r["as_of_date"] == latest}
            if len(values) > 1:
                status = "conflicting_versions"
            else:
                status = "equal" if values.pop() == Decimal(cell["value_vnd"]) else "different"
        else:
            status = "after_question_date" if rows else "no_direct_observation"
        result = {"cell_id": cell["id"], "status": status}
        if include_source_rows:
            fields = ("fact_id", "value", "as_of_date", "report_version", "source_ref")
            result["snapshot_rows"] = [
                {key: row[key] for key in fields} for row in available if row["as_of_date"] == latest
            ]
        results.append(result)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--facts", required=True, type=Path)
    parser.add_argument("--question-date", type=date.fromisoformat, default=date(2026, 11, 29))
    parser.add_argument("--include-source-rows", action="store_true", help="Include internal snapshot evidence")
    args = parser.parse_args()
    cells = json.loads(Path(__file__).with_name("source-cells.json").read_bytes())
    with args.facts.open(encoding="utf-8-sig", newline="") as stream:
        results = compare(cells, csv.DictReader(stream), args.question_date, include_source_rows=args.include_source_rows)
    digest = hashlib.sha256()
    with args.facts.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    print(json.dumps({"facts_sha256": digest.hexdigest(), "question_date": str(args.question_date),
                      "counts": dict(Counter(r["status"] for r in results)), "cells": results}, indent=2))
