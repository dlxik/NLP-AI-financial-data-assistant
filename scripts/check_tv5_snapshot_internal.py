"""TV5 internal consistency check for the private VN30 Snapshot handoff.

This compares facts with raw_statement rows from the *same* Vietcap extraction and
recomputes derived equity values. It is not independent issuer-PDF verification.
Only aggregate counts and failing fact IDs are written to Git-ignored runs/.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def raw_key(row: dict[str, str]) -> tuple[str, str, str, str, str, str]:
    return (
        row["ticker"], row["section"], row["fiscal_year"],
        row["period_kind"], row["length_report"], row["raw_field"],
    )


def direct_key(row: dict[str, str]) -> tuple[str, str, str, str, str, str] | None:
    parts = row["source_ref"].split(":")
    if len(parts) != 5 or parts[0] != "vci":
        return None
    _, ticker, period, section, field = parts
    if ticker != row["ticker"] or section != row["statement_type"]:
        return None
    if row["period_type"] == "FY":
        if period != f"FY{row['fiscal_year']}":
            return None
        return ticker, section, row["fiscal_year"], "FY", "5", field
    if row["period_type"] == "Q":
        if period != f"{row['fiscal_year']}Q{row['fiscal_quarter']}":
            return None
        return ticker, section, row["fiscal_year"], "Q", row["fiscal_quarter"], field
    return None


def check(facts: list[dict[str, str]], raw: list[dict[str, str]]) -> dict:
    raw_by_key: dict[tuple[str, str, str, str, str, str], list[str]] = defaultdict(list)
    for row in raw:
        raw_by_key[raw_key(row)].append(row["raw_value"])
    facts_by_id = {row["fact_id"]: row for row in facts}
    if len(facts_by_id) != len(facts):
        raise ValueError("duplicate fact_id in Snapshot")

    counts: Counter[str] = Counter()
    failures: dict[str, list[str]] = defaultdict(list)
    for row in facts:
        fact_id = row["fact_id"]
        try:
            actual = Decimal(row["value"])
            if not row["derived_from"].strip():
                key = direct_key(row)
                if key is None:
                    status = "direct_invalid_source_ref"
                else:
                    candidates = raw_by_key.get(key, [])
                    if not candidates:
                        status = "direct_missing_raw"
                    elif len(candidates) != 1:
                        status = "direct_ambiguous_raw"
                    elif actual != Decimal(candidates[0]):
                        status = "direct_value_mismatch"
                    else:
                        status = "direct_match"
            else:
                derivation = json.loads(row["derived_from"])
                inputs = derivation.get("inputs", [])
                if derivation.get("formula") != "equity_total - nci" or len(inputs) != 2:
                    status = "derived_unsupported_formula"
                elif any(fact_id_input not in facts_by_id for fact_id_input in inputs):
                    status = "derived_missing_input"
                else:
                    lhs, rhs = (facts_by_id[fact_id_input] for fact_id_input in inputs)
                    same_scope = all(
                        lhs[field] == rhs[field] == row[field]
                        for field in ("ticker", "fiscal_year", "fiscal_quarter", "period_type", "consolidation_scope")
                    )
                    if not same_scope or lhs["item_code"] != "equity_total" or rhs["item_code"] != "nci":
                        status = "derived_wrong_inputs"
                    elif actual != Decimal(lhs["value"]) - Decimal(rhs["value"]):
                        status = "derived_value_mismatch"
                    else:
                        status = "derived_match"
        except (InvalidOperation, ValueError, TypeError, KeyError, json.JSONDecodeError):
            status = "invalid_record"
        counts[status] += 1
        if not status.endswith("_match"):
            failures[status].append(fact_id)
    return {
        "scope": "same_handoff_internal_consistency_not_issuer_pdf_audit",
        "fact_count": len(facts),
        "raw_count": len(raw),
        "counts": dict(sorted(counts.items())),
        "failing_fact_ids": dict(sorted(failures.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check private Snapshot against its same-source raw table")
    parser.add_argument("--facts", type=Path, default=ROOT / "data/snapshots/v1.0/fact_financials_vn30_v1.0.csv")
    parser.add_argument("--raw", type=Path, default=ROOT / "data/snapshots/v1.0/raw_statements_v1.0.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/tv5-audit/internal-consistency.json")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "runs").resolve()):
        parser.error("output must stay inside Git-ignored runs/")
    result = check(load_csv(args.facts), load_csv(args.raw))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("scope", "fact_count", "raw_count", "counts")}, indent=2))
    return 0 if not result["failing_fact_ids"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
