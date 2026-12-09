"""Verify the Phase 1 pilot PDF archive against its frozen verification manifest.

The archive covers 5 tickers x 23 quarters (``2021Q1..2026Q3``), i.e. 115 source
reports. ``data/reference/pilot_pdf_verification_v0.3.json`` records the path
and SHA-256 that were accepted on 2026-12-09. This script re-hashes every file
and cross-checks the archive CSV, so another machine can confirm the same
bytes without downloading anything.

Usage::

    python scripts/verify_pdf_archive.py
    python scripts/verify_pdf_archive.py --report runs/pdf-archive-recheck.json

PDF files stay outside Git (``data/raw/*``); only this check and the JSON
manifest are committed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_VERIFICATION = ROOT / "data/reference/pilot_pdf_verification_v0.3.json"
DEFAULT_MANIFEST = ROOT / "data/reference/phase1_pdf_archive_v0.3.csv"
EXPECTED_REPORTS = 115


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text_file(path: Path) -> str:
    """Hash văn bản theo quy ước LF của repo (bỏ qua CRLF do core.autocrlf)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def pdf_header_ok(path: Path) -> bool:
    with path.open("rb") as handle:
        return handle.read(5) == b"%PDF-"


def load_archive_manifest(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    return {row["source_report_id"]: row for row in rows}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verification", type=Path, default=DEFAULT_VERIFICATION)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--report", type=Path, default=None, help="Ghi JSON kết quả vào đường dẫn này")
    args = parser.parse_args()
    args.verification = args.verification.resolve()
    args.manifest = args.manifest.resolve()

    verification = json.loads(args.verification.read_text(encoding="utf-8"))
    records = verification["pdfs"]
    failures: list[dict[str, str]] = []
    per_ticker: Counter[str] = Counter()
    total_bytes = 0

    manifest_hash = sha256_text_file(args.manifest)
    recorded_manifest_hash = verification.get("manifest_sha256", "")
    if manifest_hash != recorded_manifest_hash:
        failures.append(
            {
                "check": "archive_manifest_sha256",
                "expected": recorded_manifest_hash,
                "actual": manifest_hash,
                "detail": args.manifest.relative_to(ROOT).as_posix(),
            }
        )

    archive = load_archive_manifest(args.manifest)
    seen: set[str] = set()

    for record in records:
        source_id = record["source_report_id"]
        ticker = record["ticker"]
        expected = record["expected_sha256"]
        path = ROOT / record["local_pdf_path"]

        if source_id in seen:
            failures.append({"check": "duplicate_source_report_id", "source_report_id": source_id})
        seen.add(source_id)

        if source_id not in archive:
            failures.append({"check": "missing_from_archive_manifest", "source_report_id": source_id})
        elif archive[source_id]["expected_sha256"] != expected:
            failures.append(
                {
                    "check": "expected_sha256_differs_from_archive_manifest",
                    "source_report_id": source_id,
                    "expected": archive[source_id]["expected_sha256"],
                    "actual": expected,
                }
            )

        if record.get("status") != "VERIFIED":
            failures.append(
                {
                    "check": "status_not_verified",
                    "source_report_id": source_id,
                    "actual": str(record.get("status", "")),
                }
            )

        if not path.exists():
            failures.append({"check": "file_missing", "source_report_id": source_id, "path": record["local_pdf_path"]})
            continue

        size = path.stat().st_size
        actual_hash = sha256_file(path)
        total_bytes += size

        if int(record.get("bytes", -1)) != size:
            failures.append(
                {
                    "check": "size_mismatch",
                    "source_report_id": source_id,
                    "expected": str(record.get("bytes")),
                    "actual": str(size),
                }
            )
        if record.get("actual_sha256") != expected:
            failures.append(
                {
                    "check": "recorded_actual_differs_from_expected",
                    "source_report_id": source_id,
                    "expected": expected,
                    "actual": str(record.get("actual_sha256")),
                }
            )
        if actual_hash != expected:
            failures.append(
                {
                    "check": "sha256_mismatch",
                    "source_report_id": source_id,
                    "expected": expected,
                    "actual": actual_hash,
                }
            )
        if not pdf_header_ok(path):
            failures.append({"check": "pdf_header", "source_report_id": source_id, "path": record["local_pdf_path"]})

        per_ticker[ticker] += 1

    if len(records) != EXPECTED_REPORTS:
        failures.append(
            {
                "check": "report_count",
                "expected": str(EXPECTED_REPORTS),
                "actual": str(len(records)),
            }
        )
    if set(archive) != seen:
        failures.append(
            {
                "check": "manifest_coverage",
                "expected": str(len(archive)),
                "actual": str(len(seen)),
            }
        )

    summary = {
        "verification": args.verification.relative_to(ROOT).as_posix(),
        "verification_sha256": sha256_text_file(args.verification),
        "archive_manifest": args.manifest.relative_to(ROOT).as_posix(),
        "archive_manifest_sha256": manifest_hash,
        "hash_method": "SHA-256 of UTF-8 file bytes with LF newlines; PDF bytes as-is",
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reports_expected": EXPECTED_REPORTS,
        "reports_checked": len(records),
        "reports_verified": len(records) - len({f.get("source_report_id") for f in failures if f.get("source_report_id")}),
        "total_bytes": total_bytes,
        "per_ticker": dict(sorted(per_ticker.items())),
        "failures": failures,
    }

    text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")

    print(json.dumps({key: summary[key] for key in ("reports_checked", "total_bytes", "per_ticker")}, ensure_ascii=False))
    if failures:
        print(f"FAILED: {len(failures)} lỗi")
        for failure in failures[:20]:
            print(json.dumps(failure, ensure_ascii=False))
        return 1
    print("OK: 115/115 PDF khớp hash và biên bản.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
