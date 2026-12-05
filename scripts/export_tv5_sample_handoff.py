"""Export the locked, private TV5 sample for TV1's PDF source mapping.

This adds a readable fiscal_period without resampling or changing source values.
The output stays under runs/ and must be shared only through the team's private channel.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "runs/tv5-audit/sample-100.json"
OUTPUT = ROOT / "runs/tv5-audit/chi-sample-100-handoff.json"
LOCKED_SHA256 = "54ed9eb451fb52a87aa951facfaa7e524b8de93542c5fbfd6fa3fff724fb6220"
FIELDS = (
    "fact_id",
    "ticker",
    "statement_type",
    "item_code",
    "item_name_vi",
    "fiscal_year",
    "fiscal_quarter",
    "period_type",
    "period_start",
    "period_end",
    "report_version",
    "as_of_date",
    "source_report_id",
    "source_ref",
    "derived_from",
    "value",
    "unit",
    "consolidation_scope",
)


def fiscal_period(row: dict) -> str:
    year = str(row["fiscal_year"])
    quarter = int(row["fiscal_quarter"])
    period_type = row["period_type"]
    if period_type == "FY" and quarter == 0:
        return f"{year}FY"
    if period_type in {"Q", "YTD"} and 1 <= quarter <= 4:
        return f"{year}{period_type}Q{quarter}" if period_type == "YTD" else f"{year}Q{quarter}"
    raise ValueError(f"Unsupported period for fact_id={row['fact_id']}: {period_type}/{quarter}")


def build_handoff(sample: dict, sample_sha256: str) -> dict:
    rows = sample["rows"]
    if len(rows) != 100 or len({row["fact_id"] for row in rows}) != 100:
        raise ValueError("Expected exactly 100 unique fact_id values")
    handoff_rows = []
    for row in rows:
        missing = [field for field in FIELDS if field not in row]
        if missing:
            raise ValueError(f"Missing {missing} for fact_id={row.get('fact_id')}")
        if not all(row[field] for field in ("ticker", "item_code", "as_of_date", "source_report_id")):
            raise ValueError(f"Incomplete source identity for fact_id={row['fact_id']}")
        handoff_rows.append({
            **{field: row[field] for field in FIELDS},
            "fiscal_period": fiscal_period(row),
            "value_type": "derived" if row["derived_from"] else "direct",
        })
    return {
        "handoff_for": "TV1/Chi: map each locked TV5 value to the matching issuer PDF and page/cell",
        "sample_sha256": sample_sha256,
        "snapshot_sha256": sample["snapshot_sha256"],
        "seed": sample["seed"],
        "audit_status": sample["audit_status"],
        "row_count": len(handoff_rows),
        "rows": handoff_rows,
    }


def main() -> None:
    raw = SAMPLE.read_bytes()
    sample_sha256 = hashlib.sha256(raw).hexdigest()
    if sample_sha256 != LOCKED_SHA256:
        raise ValueError(f"Locked sample hash mismatch: {sample_sha256}")
    handoff = build_handoff(json.loads(raw), sample_sha256)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(handoff, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {handoff['row_count']} unchanged sample facts to {OUTPUT}")


if __name__ == "__main__":
    main()
