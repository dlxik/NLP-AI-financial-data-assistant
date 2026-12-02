"""Tải/đối chiếu 5 PDF nguồn pilot và ghi biên bản hash.

PDF không được commit vào repo (bản quyền, dung lượng — xem ``.gitignore``).
Thứ được bàn giao là: URL chính thức + SHA-256 trong
``data/reference/pilot_pdf_manifest_2021_2026.csv`` và biên bản kiểm tra này.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/reference/pilot_pdf_manifest_2021_2026.csv"
DEFAULT_REPORT = ROOT / "data/reference/pilot_pdf_verification.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, dest: Path, timeout: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (academic research)"})
    with urllib.request.urlopen(request, timeout=timeout) as response, dest.open("wb") as output:
        shutil.copyfileobj(response, output)


def verify(
    manifest_path: Path,
    *,
    download: bool = False,
    timeout: int = 180,
    tickers: set[str] | None = None,
) -> tuple[pd.DataFrame, list[dict]]:
    manifest = pd.read_csv(manifest_path, dtype=str).fillna("")
    results: list[dict] = []
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for row in manifest.to_dict("records"):
        if not row["pdf_url"]:
            continue
        if tickers is not None and row["ticker"].upper() not in tickers:
            continue

        path = ROOT / row["local_pdf_path"]
        if not path.exists() and download:
            _download(row["pdf_url"], path, timeout)

        if not path.exists():
            status, actual, size = "MISSING", "", 0
        else:
            actual = sha256_file(path)
            size = path.stat().st_size
            status = "VERIFIED" if actual == row["expected_sha256"] else "HASH_MISMATCH"

        manifest.loc[
            manifest["source_report_id"] == row["source_report_id"], "status"
        ] = status
        results.append(
            {
                "ticker": row["ticker"],
                "source_report_id": row["source_report_id"],
                "local_pdf_path": row["local_pdf_path"],
                "pdf_url": row["pdf_url"],
                "expected_sha256": row["expected_sha256"],
                "actual_sha256": actual,
                "bytes": size,
                "status": status,
                "checked_at": checked_at,
            }
        )

    return manifest, results


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify pilot source PDFs against manifest hashes")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--download", action="store_true", help="Tải PDF còn thiếu từ pdf_url")
    parser.add_argument("--write-manifest", action="store_true", help="Ghi lại cột status vào manifest CSV")
    parser.add_argument("--ticker", action="append", help="Chỉ kiểm tra mã này (lặp được)")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--strict", action="store_true", help="Trả mã lỗi nếu có PDF thiếu/sai hash")
    args = parser.parse_args()

    tickers = {t.upper() for t in args.ticker} if args.ticker else None
    manifest, results = verify(args.manifest, download=args.download, timeout=args.timeout, tickers=tickers)

    if args.write_manifest:
        manifest.to_csv(args.manifest, index=False, encoding="utf-8")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps(
            {
                "manifest": args.manifest.relative_to(ROOT).as_posix(),
                "checked_at": results[0]["checked_at"] if results else "",
                "pdfs": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    counts: dict[str, int] = {}
    for rec in results:
        counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    print(f"Checked {len(results)} pilot PDFs: {counts}. Report -> {args.report}")
    if args.strict and any(r["status"] != "VERIFIED" for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
