"""Select a reproducible, quota-checked TV5 audit sample from the private Snapshot.

The output contains licensed source rows and must stay under the Git-ignored runs/ tree.
Selection is not a PDF audit: a reviewer still checks every selected value against the
issuer report, including all inputs of derived values.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
QUOTAS = {
    "non_financial": 50,
    "bank": 30,
    "BS": 25,
    "IS": 35,
    "CF": 20,
    "Q": 40,
    "FY_YTD": 30,
    "reviewed_audited_restated": 15,
    "direct": 70,
    "derived": 30,
}
AXES = (
    ("non_financial", "bank"),
    ("BS", "IS", "CF"),
    ("Q", "FY_YTD"),
    ("direct", "derived"),
)
CAPS = {
    category: 100 - sum(QUOTAS[other] for other in axis if other != category)
    for axis in AXES
    for category in axis
}


def strata(row: dict[str, str]) -> frozenset[str]:
    group = row["entity_group"]
    statement = row["statement_type"]
    period = "Q" if row["period_type"] == "Q" else "FY_YTD"
    origin = "derived" if row["derived_from"].strip() else "direct"
    if group not in AXES[0] or statement not in AXES[1] or row["period_type"] not in {"Q", "FY", "YTD"}:
        raise ValueError(f"unknown Snapshot stratum for fact_id={row['fact_id']}")
    result = {group, statement, period, origin}
    if row["report_version"].lower() in {"reviewed", "audited", "restated"}:
        result.add("reviewed_audited_restated")
    return frozenset(result)


def sample_rows(rows: list[dict[str, str]], seed: int = 20261205) -> tuple[list[dict[str, str]], dict[str, int]]:
    if len(rows) < 100 or len({row["fact_id"] for row in rows}) != len(rows):
        raise ValueError("Snapshot needs >=100 rows with unique fact_id")
    labels = [strata(row) for row in rows]
    population = Counter(label for categories in labels for label in categories)
    impossible = {label: quota for label, quota in QUOTAS.items() if population[label] < quota}
    if impossible:
        raise ValueError(f"population cannot satisfy quotas: {impossible}")

    # Rarity-weighted greedy selection. All quotas are checked after every attempt;
    # a failed combination is never silently relaxed.
    for attempt in range(20):
        rng = random.Random(seed + attempt)
        order = list(range(len(rows)))
        rng.shuffle(order)
        picked: list[int] = []
        counts: Counter[str] = Counter()
        remaining = set(order)
        for _ in range(100):
            best = None
            best_score = -1.0
            for index in order:
                if index not in remaining or any(counts[k] >= CAPS[k] for k in labels[index] if k in CAPS):
                    continue
                score = sum(
                    max(0, QUOTAS[k] - counts[k]) / max(1, population[k] - counts[k])
                    for k in labels[index]
                )
                if score > best_score:
                    best, best_score = index, score
            if best is None:
                break
            picked.append(best)
            remaining.remove(best)
            counts.update(labels[best])
        if len(picked) == 100 and all(counts[k] >= quota for k, quota in QUOTAS.items()):
            return [rows[index] for index in picked], dict(sorted(counts.items()))
    raise ValueError("could not satisfy joint quotas; inspect stratum intersections, do not relax silently")


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare TV5's private 100-value audit sample")
    parser.add_argument("--facts", type=Path, default=ROOT / "data/snapshots/v1.0/fact_financials_vn30_v1.0.csv")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/reference/snapshot_v1.0_manifest.json")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/tv5-audit/sample-100.json")
    parser.add_argument("--seed", type=int, default=20261205)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "runs").resolve()):
        parser.error("output must stay inside the Git-ignored runs/ directory")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    expected = next(item for item in manifest["data_files"] if item["format"] == "long_csv")
    actual_sha = hashlib.sha256(args.facts.read_bytes()).hexdigest()
    if actual_sha != expected["sha256"]:
        raise ValueError(f"Snapshot SHA-256 mismatch: {actual_sha}")
    with args.facts.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != expected["rows"]:
        raise ValueError(f"Snapshot row count mismatch: {len(rows)}")
    selected, counts = sample_rows(rows, args.seed)
    payload = {
        "snapshot_sha256": actual_sha,
        "population_count": len(rows),
        "seed": args.seed,
        "quota_minimums": QUOTAS,
        "sample_counts": counts,
        "audit_status": "not_reviewed_against_issuer_pdfs",
        "rows": selected,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Selected {len(selected)} rows; private file: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
