"""Private TV5 audit of Chi's Phase-4 source ZIPs (no Gold/model-log access).

Read ZIPs in place so the PDFs need not be copied out of the handoff folder.
Outputs contain only checks and locator candidates, never PDF bytes or Test text.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path

try:
    import fitz
except ImportError as exc:
    raise SystemExit("This optional PDF audit needs PyMuPDF: pip install PyMuPDF") from exc


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sum_table(data: bytes) -> dict[str, str]:
    result = {}
    for line in data.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or name in result:
            raise ValueError(f"Invalid or duplicate SHA256SUMS entry: {line}")
        result[name] = digest
    return result


def numeric_forms(value: int) -> dict[str, set[str]]:
    """PDF display forms at VND, thousand VND, million VND scales."""
    forms = {}
    for scale, divisor in (("VND", 1), ("thousand_VND", 1000), ("million_VND", 1000000)):
        if value % divisor:
            continue
        n = abs(value // divisor)
        digits = str(n)
        if len(digits) < 4:
            continue  # Too many false-positive matches on a financial-statement page.
        forms[scale] = {
            digits,
            f"{n:,}".replace(",", "."),
            f"{n:,}",
            f"{n:,}".replace(",", " "),
        }
    return forms


def page_matches(text: str, forms: dict[str, set[str]]) -> list[dict]:
    matches = []
    for scale, spellings in forms.items():
        for spelling in spellings:
            # Avoid finding 12,345 within 912,3456 or in an unrelated reference.
            pattern = r"(?<![\d.,])" + re.escape(spelling).replace(r"\ ", r"\s+") + r"(?![\d.,])"
            hit = re.search(pattern, text)
            if hit:
                matches.append({"scale": scale, "displayed": spelling,
                                "context": " ".join(text[max(0, hit.start()-65):hit.end()+65].split())})
    return matches


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--batch-dir", type=Path, required=True)
    p.add_argument("--review", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--visual-checks", type=Path,
                   help="Optional private list of fact IDs already visually checked")
    p.add_argument("--scan-pages", type=int, default=25)
    args = p.parse_args()
    if args.out.exists():
        raise SystemExit(f"Refusing to overwrite {args.out}")
    batch_index_data = (args.batch_dir / "batch-index.json").read_bytes()
    batch_index = json.loads(batch_index_data)
    outer_sums = sum_table((args.batch_dir / "SHA256SUMS.txt").read_bytes())
    missing_outer_files = sorted(name for name in outer_sums
                                 if not (args.batch_dir / name).is_file())
    if outer_sums["batch-index.json"] != sha256(batch_index_data):
        raise ValueError("batch-index.json SHA mismatch")

    review = json.loads(args.review.read_text(encoding="utf-8"))
    refs_by_report = defaultdict(dict)
    for case in review:
        for ref in case.get("source_refs", []):
            if not ref.get("missing"):
                refs_by_report[ref["source_report_id"]][ref["fact_id"]] = ref

    reports = {}
    pdfs = {}
    pdf_digests = set()
    batch_results = []
    for batch in batch_index["batches"]:
        zip_name = batch["zip_path"]
        zip_path = args.batch_dir / zip_name
        if zip_path.stat().st_size != batch["zip_bytes"]:
            raise ValueError(f"ZIP byte length mismatch: {zip_name}")
        digest = sha256(zip_path.read_bytes())
        if digest != batch["zip_sha256"] or digest != outer_sums[zip_name]:
            raise ValueError(f"Outer ZIP hash mismatch: {zip_name}")
        prefix = batch["batch_id"] + "/"
        with zipfile.ZipFile(zip_path) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"ZIP CRC error: {zip_name}")
            embedded_sums = sum_table(archive.read(prefix + "SHA256SUMS.txt"))
            member_names = {n.filename for n in archive.infolist() if not n.is_dir()}
            for member in member_names:
                rel = member.removeprefix(prefix)
                if not member.startswith(prefix) or rel == "SHA256SUMS.txt":
                    continue
                data = archive.read(member)
                if embedded_sums.get(rel) != sha256(data):
                    raise ValueError(f"Inner hash mismatch: {zip_name} {rel}")
            if set(embedded_sums) != {n.removeprefix(prefix) for n in member_names} - {"SHA256SUMS.txt"}:
                raise ValueError(f"Inner manifest coverage mismatch: {zip_name}")
            manifest = json.loads(archive.read(prefix + "manifest.json"))
            if manifest["batch_id"] != batch["batch_id"]:
                raise ValueError(f"Batch name mismatch: {zip_name}")
            if manifest["report_id_count"] != batch["report_id_count"]:
                raise ValueError(f"Report count mismatch: {zip_name}")
            if manifest["unique_source_pdf_count"] != batch["unique_pdf_count"]:
                raise ValueError(f"PDF count mismatch: {zip_name}")
            if manifest["page_line_locator_count"] != 0:
                raise ValueError(f"Unexpected claimed locators: {zip_name}")
            for report_id in manifest["report_ids"]:
                if report_id in reports:
                    raise ValueError(f"Duplicate report ID: {report_id}")
                reports[report_id] = {"batch": zip_name, "source_pdf": None}
            for pdf in manifest["source_pdfs"]:
                path = prefix + pdf["pdf_path"]
                data = archive.read(path)
                if sha256(data) != pdf["pdf_sha256"] or len(data) != pdf["pdf_bytes"]:
                    raise ValueError(f"PDF hash/size mismatch: {zip_name} {path}")
                if pdf["pdf_sha256"] in pdf_digests:
                    raise ValueError(f"Duplicate source PDF bytes: {zip_name} {path}")
                pdf_digests.add(pdf["pdf_sha256"])
                with fitz.open(stream=data, filetype="pdf") as doc:
                    if len(doc) != pdf["pdf_pages"]:
                        raise ValueError(f"PDF page count mismatch: {zip_name} {path}")
                    linked = []
                    for report_id in pdf["report_ids"]:
                        if report_id not in reports or reports[report_id]["source_pdf"] is not None:
                            raise ValueError(f"Unexpected PDF-to-report link: {report_id}")
                        reports[report_id]["source_pdf"] = path
                        linked.extend(refs_by_report.get(report_id, {}).values())
                    candidates = {}
                    for ref in linked:
                        candidates.setdefault(ref["fact_id"], {"ref": ref, "hits": []})
                    for page_index in range(min(len(doc), args.scan_pages)):
                        text = doc[page_index].get_text()
                        for item in candidates.values():
                            for hit in page_matches(text, numeric_forms(int(item["ref"]["value"]))):
                                item["hits"].append({"pdf_page": page_index + 1, **hit})
                    for fact_id, item in candidates.items():
                        pdfs[fact_id] = {
                            "fact_id": fact_id,
                            "source_report_id": item["ref"]["source_report_id"],
                            "item_code": item["ref"]["item_code"],
                            "value_vnd": item["ref"]["value"],
                            "pdf_path_in_zip": path,
                            "pdf_sha256": pdf["pdf_sha256"],
                            "pdf_pages_scanned": min(len(doc), args.scan_pages),
                            "text_hits": item["hits"],
                            "review_status": "candidate_only_not_visually_verified",
                        }
            batch_results.append({"batch": zip_name, "sha256": digest,
                                  "report_ids": len(manifest["report_ids"]),
                                  "pdfs": len(manifest["source_pdfs"]),
                                  "inner_files_verified": len(embedded_sums),
                                  "locator_count_claimed": manifest["page_line_locator_count"]})

    if set(reports) != set(refs_by_report) or any(r["source_pdf"] is None for r in reports.values()):
        raise ValueError("The 52 requested report IDs are not covered exactly once")
    if set(pdfs) != {fid for refs in refs_by_report.values() for fid in refs}:
        raise ValueError("Not all referenced facts have a source PDF")
    result = {
        "status": "source_received_locator_review_pending",
        "review_sha256": sha256(args.review.read_bytes()),
        "batch_index_sha256": sha256(batch_index_data),
        "missing_outer_files_listed_in_SHA256SUMS": missing_outer_files,
        "batches": batch_results,
        "report_id_count": len(reports),
        "unique_pdf_count": len(pdf_digests),
        "unique_fact_count": len(pdfs),
        "facts_with_text_hit": sum(bool(x["text_hits"]) for x in pdfs.values()),
        "facts_without_text_hit": [fid for fid, x in pdfs.items() if not x["text_hits"]],
        "findings": list(pdfs.values()),
        "limits": ["Text hits are locator candidates, not visual page/line verification.",
                   "Source file hash does not prove publication at as_of_date.",
                   "Missing Snapshot cells remain missing; a PDF alone does not change the locked Snapshot."],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.visual_checks:
        reviewed = json.loads(args.visual_checks.read_text(encoding="utf-8"))
        visually_checked = {row["fact_id"] for row in reviewed["facts"]
                            if row["matches_snapshot"]}
        if not visually_checked <= set(pdfs):
            raise ValueError("Visual review references a fact outside the 36-case sample")
        locator_path = args.out.with_name(args.out.stem + "-locator-request.csv")
        if locator_path.exists():
            raise ValueError(f"Refusing to overwrite {locator_path}")
        fields = ["fact_id", "source_report_id", "item_code", "value_vnd",
                  "source_ref", "as_of_date", "pdf_sha256", "pdf_path_in_zip",
                  "pdf_page", "printed_page", "line_code_or_description",
                  "column_date", "displayed_value", "display_unit", "review_note"]
        with locator_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for fact_id, item in sorted(pdfs.items()):
                if fact_id in visually_checked:
                    continue
                ref = refs_by_report[item["source_report_id"]][fact_id]
                writer.writerow({"fact_id": fact_id,
                                 "source_report_id": item["source_report_id"],
                                 "item_code": item["item_code"],
                                 "value_vnd": item["value_vnd"],
                                 "source_ref": ref["source_ref"],
                                 "as_of_date": ref["as_of_date"],
                                 "pdf_sha256": item["pdf_sha256"],
                                 "pdf_path_in_zip": item["pdf_path_in_zip"],
                                 "review_note": "Please provide exact PDF page/printed page, row, column, displayed value/unit, and original publication date evidence; TV5 will verify independently."})
        print("locator_request", locator_path, "rows", len(pdfs) - len(visually_checked),
              "sha256", sha256(locator_path.read_bytes()))
    print(json.dumps({k: v for k, v in result.items()
                      if k not in {"findings", "facts_without_text_hit"}},
                     ensure_ascii=False, indent=2))
    print("audit_output", args.out, "sha256", sha256(args.out.read_bytes()))


if __name__ == "__main__":
    main()
