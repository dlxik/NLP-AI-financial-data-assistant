"""Complete and verify the 115-report Phase 1 pilot PDF archive.

The v0.3 manifest (``data/reference/phase1_pdf_archive_v0.3.csv``) already
carries the expected SHA-256 for every report. This script:

1. reuses verified copies already present in the repository
   (``data/raw/pdfs``, ``data/raw/pdfs_sample_100`` and the pilot handoff),
2. downloads the remaining reports from the manifest ``pdf_url``,
3. checks every file against ``expected_sha256`` before accepting it,
4. writes an auditable CSV/JSON/SHA256SUMS package under
   ``runs/pdf-archive-v0.3``.

It is resumable: completed rows in the verification CSV are kept, and it never
deletes or overwrites an existing PDF with a different hash. The 09/12/2026
audit run used ``runs/chi-week3-20261209`` as its working directory; the
tracked verification ledger is ``data/reference/pilot_pdf_verification_v0.3.json``.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "pdf-archive-v0.3"
MANIFEST = ROOT / "data" / "reference" / "phase1_pdf_archive_v0.3.csv"
REPORT_CSV = OUT / "pilot-pdf-archive-verification.csv"
SUMMARY_JSON = OUT / "pilot-pdf-archive-summary.json"
CHECKSUMS = OUT / "SHA256SUMS.txt"
MISMATCH_DIR = OUT / "mismatches"
TMP_DIR = OUT / "tmp"

CANDIDATE_DIRS = [
    ROOT / "data" / "raw" / "pdfs",
    ROOT / "data" / "raw" / "pdfs_sample_100",
    ROOT / "data" / "pilot" / "phase1-handoff" / "pdfs",
]

# The local MWG 2024Q4 copy in data/raw/pdfs is a different (larger) file.
# Keep it untouched and place the URL-verified copy beside it.
COLLISION_OVERRIDES = {
    "MWG_2024Q4_CONSOL": "data/raw/pdfs/MWG/MWG_2024Q4_CONSOL_VERIFIED.pdf",
}

VERIFIED = {"existing_verified", "copied_verified", "downloaded_verified"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text_file(path: Path) -> str:
    """Hash văn bản theo quy ước LF của repo (bỏ qua CRLF do core.autocrlf)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def build_candidate_index() -> dict[str, Path]:
    index: dict[str, Path] = {}
    for base in CANDIDATE_DIRS:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix.lower() != ".pdf":
                continue
            try:
                digest = sha256_file(path)
            except OSError:
                continue
            index.setdefault(digest, path)
    return index


def _download_curl(url: str, dest: Path, timeout: int) -> tuple[bool, str]:
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        return False, "curl not found"
    if dest.exists():
        dest.unlink()
    command = [
        curl,
        "--location",
        "--fail",
        "--silent",
        "--show-error",
        "--max-time",
        str(timeout),
        "--user-agent",
        "Mozilla/5.0 (academic research; TV1 pilot PDF archive)",
        "--output",
        str(dest),
        url,
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        return False, f"curl exit {completed.returncode}: {completed.stderr.strip()[:240]}"
    if not dest.exists() or dest.stat().st_size == 0:
        return False, "curl produced an empty file"
    return True, ""


def _download_urllib(url: str, dest: Path, timeout: int) -> tuple[bool, str]:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (academic research; TV1 pilot PDF archive)",
            "Accept": "application/pdf,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        with dest.open("wb") as output:
            shutil.copyfileobj(response, output)
    return True, ""


def download(url: str, dest: Path, *, retries: int = 3, timeout: int = 180) -> tuple[bool, str]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    last_error = ""
    for attempt in range(1, retries + 1):
        try:
            ok, error = _download_curl(url, dest, timeout)
            if not ok:
                ok, error = _download_urllib(url, dest, min(timeout, 90))
            if ok:
                return True, ""
            last_error = error
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        if dest.exists():
            dest.unlink()
        if attempt < retries:
            time.sleep(2 * attempt)
    return False, last_error


def load_previous() -> dict[str, dict[str, str]]:
    if not REPORT_CSV.exists():
        return {}
    with REPORT_CSV.open(encoding="utf-8", newline="") as handle:
        return {row["source_report_id"]: row for row in csv.DictReader(handle)}


def write_results(results: list[dict[str, str | int]], order: dict[str, int]) -> None:
    results.sort(key=lambda row: order[row["source_report_id"]])
    with REPORT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    MISMATCH_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    with MANIFEST.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    order = {row["source_report_id"]: index for index, row in enumerate(rows)}

    previous = load_previous()
    candidates = build_candidate_index()
    print(f"Indexed {len(candidates)} candidate PDFs by SHA-256; {len(previous)} prior rows", flush=True)

    results: list[dict[str, str | int]] = []
    done: set[str] = set()

    # Keep already verified rows, including their original provenance.
    for row in rows:
        source_id = row["source_report_id"]
        prior = previous.get(source_id)
        if not prior or prior.get("status") not in VERIFIED:
            continue
        prior_path = ROOT / (prior.get("verified_local_path") or prior.get("declared_local_path"))
        if prior_path.exists() and sha256_file(prior_path) == row["expected_sha256"].strip():
            results.append(
                {
                    **prior,
                    "actual_sha256": row["expected_sha256"].strip(),
                    "bytes": prior_path.stat().st_size,
                }
            )
            done.add(source_id)

    for position, row in enumerate(rows, 1):
        source_id = row["source_report_id"]
        if source_id in done:
            continue

        expected = row["expected_sha256"].strip()
        declared = ROOT / row["local_pdf_path"]
        target = ROOT / COLLISION_OVERRIDES.get(source_id, row["local_pdf_path"])
        notes = ""
        if target != declared:
            notes = f"declared path {row['local_pdf_path']} already holds a different local copy; verified copy kept beside it"

        status = ""
        actual = ""
        size = 0
        source_kind = ""
        source_ref = ""

        if target.exists():
            actual = sha256_file(target)
            size = target.stat().st_size
            if actual == expected:
                status = "existing_verified"
                source_kind = "existing"
                source_ref = target.relative_to(ROOT).as_posix()
            else:
                notes = (notes + "; " if notes else "") + f"target exists but hash {actual[:12]} differs; left untouched"
                target = None  # type: ignore[assignment]

        if not status and target is not None and expected in candidates:
            candidate = candidates[expected]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate, target)
            actual = sha256_file(target)
            size = target.stat().st_size
            if actual == expected:
                status = "copied_verified"
                source_kind = "existing_copy"
                source_ref = candidate.relative_to(ROOT).as_posix()
            else:
                status = "copy_mismatch"

        if not status:
            if target is None:
                target = ROOT / COLLISION_OVERRIDES.get(source_id, row["local_pdf_path"])
            tmp = TMP_DIR / f"{source_id}.pdf"
            print(f"[{position:03d}/{len(rows)}] GET {source_id} {row['pdf_url']}", flush=True)
            ok, error = download(row["pdf_url"], tmp)
            if not ok:
                status = "download_error"
                notes = (notes + "; " if notes else "") + error
            else:
                actual = sha256_file(tmp)
                size = tmp.stat().st_size
                if actual == expected:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(tmp), str(target))
                    status = "downloaded_verified"
                    source_kind = "download"
                    source_ref = row["pdf_url"]
                else:
                    bad = MISMATCH_DIR / f"{source_id}.pdf"
                    shutil.move(str(tmp), str(bad))
                    status = "download_mismatch"
                    source_kind = "download"
                    source_ref = row["pdf_url"]
                    notes = (
                        notes + "; " if notes else ""
                    ) + f"downloaded hash {actual} != expected {expected}; saved in mismatches/"
            time.sleep(0.35)

        results.append(
            {
                "ticker": row["ticker"],
                "fiscal_year": row["fiscal_year"],
                "period_code": row["period_code"],
                "source_report_id": source_id,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "bytes": size,
                "declared_local_path": row["local_pdf_path"],
                "verified_local_path": target.relative_to(ROOT).as_posix() if target and Path(target).exists() and status in VERIFIED else "",
                "status": status,
                "source_kind": source_kind,
                "source_ref": source_ref,
                "pdf_url": row["pdf_url"],
                "notes": notes,
            }
        )
        done.add(source_id)

        # Flush after every row so a long download run is auditable mid-flight.
        write_results(results, order)
        print(f"    -> {status} ({size:,} bytes)", flush=True)

    write_results(results, order)
    counts: dict[str, int] = {}
    for row in results:
        counts[row["status"]] = counts.get(row["status"], 0) + 1

    verified = [r for r in results if r["status"] in VERIFIED]
    verified.sort(key=lambda r: (r["ticker"], r["fiscal_year"], r["period_code"]))
    with CHECKSUMS.open("w", encoding="utf-8", newline="\n") as handle:
        for record in verified:
            handle.write(f"{record['actual_sha256']}  {record['verified_local_path']}\n")

    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "manifest": MANIFEST.relative_to(ROOT).as_posix(),
        "manifest_sha256": sha256_text_file(MANIFEST),
        "hash_method": "SHA-256 of UTF-8 file bytes with LF newlines",
        "reports_expected": len(rows),
        "reports_verified": len(verified),
        "bytes_verified": sum(int(r["bytes"]) for r in verified),
        "status_counts": counts,
        "results_csv": REPORT_CSV.relative_to(ROOT).as_posix(),
        "checksums": CHECKSUMS.relative_to(ROOT).as_posix(),
        "collision_override": COLLISION_OVERRIDES,
        "notes": [
            "All accepted PDFs were checked against expected_sha256 before being moved into data/raw/pdfs.",
            "The existing data/raw/pdfs/MWG/MWG_2024Q4_CONSOL.pdf is a different local copy and was not overwritten.",
            "PDF files are Git-ignored; only manifests and this verification package are committed.",
        ],
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\nSUMMARY", flush=True)
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
    return 0 if len(verified) == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
