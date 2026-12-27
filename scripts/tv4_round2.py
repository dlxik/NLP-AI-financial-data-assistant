"""Prepare Dev paraphrases and candidate period labels, without accessing Test."""
import argparse
import csv
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict

if __package__:
    from .tv4_dev38 import fixed_dev38
    from .build_tv4_phase4 import BASE, FACTS, WORK, read_csv, digest, write
else:
    from tv4_dev38 import fixed_dev38
    from build_tv4_phase4 import BASE, FACTS, WORK, read_csv, digest, write

STOCK = {"D401", "D402", "D403", "D407", "D408", "D409", "D422", "D423", "D424"}
ROE38 = {"D2R01", "D2R03", "D2R05", "D2R07", "D2R09"}
PUBLIC = BASE / "paraphrases-a.tsv"
PRIVATE = ROOT / "runs/phase4/tv4-round2/private-b.tsv"


def annotate(g):
    qid, period = g["question_id"], g["period"]
    year = period[4:8] if period.startswith("TTM@") else period[2:6]
    periods = [period]
    if qid in STOCK:
        periods += [year + "Q4", year + "-12-31"]
    elif qid == "D413":
        periods.append("TTM@" + year + "-12-31")
    elif qid in ROE38:
        periods.append("FY" + year)
    return dict(g, accepted_periods=periods)


def read_variant(path, originals):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if len(rows) != 27 or [r["id"] for r in rows] != [o["id"] for o in originals]:
        raise ValueError("Expected one variant per Dev ID, in original order")
    for row, original in zip(rows, originals):
        question = row["question"]
        if (set(row) != {"id", "question"} or original["ticker"] not in question
                or set(re.findall(r"20\d\d", original["question"])) - set(re.findall(r"20\d\d", question))):
            raise ValueError("Check ticker, year or columns: " + row["id"])
        if original["status"] != "ok" and re.search(
                "hỏi lại|xác nhận|làm rõ|chưa chọn|thiếu dữ liệu|không có dữ liệu", question.lower()):
            raise ValueError("Action hint: " + row["id"])
    return rows


def package(path, payload, snapshot, source):
    data = {k: json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False).encode() for k, v in payload.items()}
    manifest = dict(stage="dev_periods_pending_tv5", snapshot_sha256=snapshot,
                    original_zip_sha256=source, variant=path.stem,
                    sha256={k: hashlib.sha256(v).hexdigest() for k, v in data.items()})
    data["manifest.json"] = json.dumps(manifest, indent=2).encode()
    with zipfile.ZipFile(path, "x") as z:
        for name, raw in data.items():
            z.writestr(zipfile.ZipInfo(name), raw, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        if z.testzip() or any(z.read(k) != v for k, v in data.items()):
            raise ValueError("Archive failed verification")
    path.with_suffix(".zip.sha256").write_text(digest(path) + "  " + path.name + "\n", encoding="ascii")


def period_review(proposed, snapshot):
    approved = {"D414": ["FY2025"], "D427": ["FY2023"]}
    if any(proposed.get(qid) != periods for qid, periods in approved.items()):
        raise ValueError("Dev periods differ from the TV5 approval of 2026-12-27")
    return dict(stage="partially_approved_tv5", proposed=proposed, pending_composite=[],
                approved_composite=approved, approved_by="Linh (TV5)", recorded_by="Hiền (TV4)",
                approval_date="2026-12-27", snapshot_sha256=snapshot)


def prepare(out, source, private=None):
    if not out.resolve().is_relative_to((ROOT / "runs").resolve()):
        raise ValueError("Output must stay under runs/")
    if digest(source) != "ea12894c5bf4c548e1ccbb9faa181e5d297054d6feae9339fe8ed2ceb6e38a09":
        raise ValueError("Expected TV4 Dev v1.1")
    snapshot = digest(FACTS)
    with zipfile.ZipFile(source) as z:
        m = json.loads(z.read("manifest.json"))
        if m["snapshot_sha256"] != snapshot or any(
            hashlib.sha256(z.read(k)).hexdigest() != v for k, v in m["sha256"].items()
        ):
            raise ValueError("Snapshot or source hash mismatch")
        qs = json.loads(z.read("questions.for-runner.json"))
        gold = [annotate(g) for g in json.loads(z.read("gold.json"))]
        solutions = json.loads(z.read("solutions.json"))
    originals = read_csv(BASE / "tasks.csv")
    for q, g, s, t in zip(qs, gold, solutions, originals, strict=True):
        if (q["question_id"] != t["id"] or q["question"] != t["question"]
                or g["question_id"] != t["id"] or annotate(s["gold"]) != g):
            raise ValueError("Dev source mismatch")
        s["gold"] = g
    variants = {"dev27-original": originals, "dev27-a": read_variant(PUBLIC, originals)}
    if private:
        variants["dev27-b-private"] = read_variant(private, originals)
    texts = [re.sub(r"\W+", " ", r["question"].lower()).strip() for rows in variants.values() for r in rows]
    if len(set(texts)) != len(texts):
        raise ValueError("Duplicate wording")
    out.mkdir(parents=True, exist_ok=False)
    for label, rows in variants.items():
        questions = [dict(q, question=r["question"]) for q, r in zip(qs, rows, strict=True)]
        package(out / (label + ".zip"), {"questions.for-runner.json": questions, "gold.json": gold,
                 "solutions.json": solutions}, snapshot, digest(source))
    _, cases, meta = fixed_dev38(True)
    roe = [annotate(dev_case_to_gold_dict(q)) for q in cases if q["id"] in ROE38]
    write(out / "dev38-roe-periods.json", dict(stage="pending_tv5", source=meta, gold=roe))
    write(out / "period-review.json", period_review(
        {g["question_id"]: g["accepted_periods"] for g in gold + roe}, snapshot))
    write(out / "hashes.json", {p.name: digest(p) for p in sorted(out.iterdir()) if p.suffix in (".zip", ".json")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--source", type=Path, default=WORK / "handoff/dev-27-v1.1.zip")
    parser.add_argument("--include-private", action="store_true")
    args = parser.parse_args()
    prepare(args.out, args.source, PRIVATE if args.include_private else None)
