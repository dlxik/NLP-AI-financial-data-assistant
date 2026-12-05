"""TV5 sample-selection checks using synthetic data only."""

from __future__ import annotations

from itertools import product
import csv
import hashlib
import json
import sys

import pytest

from scripts import select_tv5_audit_sample as selector

QUOTAS = selector.QUOTAS
sample_rows = selector.sample_rows


def synthetic_population():
    rows = []
    for i, (group, statement, period, origin, version, repeat) in enumerate(
        product(
            ("non_financial", "bank"),
            ("BS", "IS", "CF"),
            ("Q", "FY"),
            ("direct", "derived"),
            ("original", "audited", "reviewed"),
            range(3),
        )
    ):
        rows.append({
            "fact_id": f"synthetic-{i}",
            "entity_group": group,
            "statement_type": statement,
            "period_type": period,
            "derived_from": "inputs" if origin == "derived" else "",
            "report_version": version,
            "source_ref": "" if i % 10 == 0 else "synthetic.pdf#p1",
        })
    return rows


def test_sample_is_deterministic_and_meets_all_quotas():
    population = synthetic_population()
    first, counts = sample_rows(population)
    second, _ = sample_rows(population)
    assert [row["fact_id"] for row in first] == [row["fact_id"] for row in second]
    assert len(first) == len({row["fact_id"] for row in first}) == 100
    assert all(counts[name] >= minimum for name, minimum in QUOTAS.items())
    # Missing source pointers remain visible to audit, not silently filtered.
    assert any(not row["source_ref"] for row in first)


def test_insufficient_population_is_rejected():
    with pytest.raises(ValueError, match="population cannot satisfy"):
        sample_rows(synthetic_population()[:100])


def test_cli_checks_snapshot_hash_and_writes_only_private_output(tmp_path, monkeypatch):
    facts = tmp_path / "snapshot.csv"
    population = synthetic_population()
    with facts.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=population[0].keys())
        writer.writeheader()
        writer.writerows(population)
    sha = hashlib.sha256(facts.read_bytes()).hexdigest()
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"data_files": [{
        "format": "long_csv", "sha256": sha, "rows": len(population),
    }]}), encoding="utf-8")
    output = tmp_path / "runs" / "audit" / "sample.json"
    monkeypatch.setattr(selector, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["selector", "--facts", str(facts), "--manifest", str(manifest), "--output", str(output)])
    assert selector.main() == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["snapshot_sha256"] == sha
    assert payload["audit_status"] == "not_reviewed_against_issuer_pdfs"
    assert len(payload["rows"]) == 100

    manifest.write_text(json.dumps({"data_files": [{
        "format": "long_csv", "sha256": "bad", "rows": len(population),
    }]}), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        selector.main()
