"""Score reviewed diagnostic cases against the sealed Phase 3 Gold, privately."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = (ROOT / "runs").resolve()
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.evaluation.io import load_gold, load_records  # noqa: E402
from fin_assistant.evaluation.phase3_diagnostics import classify_diagnostics  # noqa: E402


def _hash(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def _json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object: {path}")
    return data


def score_diagnostic_run(session: Path, score_report: Path, scorer_gold: Path,
                         register: Path, diagnostic_run: Path, output: Path) -> Path:
    session, diagnostic_run, output = (p.resolve() for p in (session, diagnostic_run, output))
    if not all(p.is_relative_to(RUNS) for p in (session, score_report.resolve(), scorer_gold.resolve(),
                                                register.resolve(), diagnostic_run, output)):
        raise ValueError("all inputs and output must remain under private runs/")
    if output.exists():
        raise ValueError("diagnostic report must be a new file")
    custody = _json(session / "custody.json")
    collection = _json(session / "collection.json")
    plan_path, collected_path = session / "plan.json", session / "collected.jsonl"
    if _hash(plan_path) != custody.get("plan_sha256") or _hash(collected_path) != collection.get("collected_sha256"):
        raise ValueError("session custody hash mismatch")
    official = _json(score_report).get("input_sha256", {})
    if (official.get("plan") != _hash(plan_path) or official.get("collected") != _hash(collected_path)
            or official.get("scorer_gold") != _hash(scorer_gold)):
        raise ValueError("diagnostic inputs differ from official TV5 score")
    cases = json.loads(register.read_text(encoding="utf-8"))
    cases = cases.get("cases", cases) if isinstance(cases, dict) else cases
    if not isinstance(cases, list):
        raise ValueError("diagnostic register must contain a list")
    report = classify_diagnostics(
        load_gold(scorer_gold), _json(plan_path), load_records(collected_path), cases,
        load_records(diagnostic_run / "records.jsonl"),
        load_records(diagnostic_run / "predictions.jsonl"),
        origin_log_sha256=_hash(collected_path),
    )
    report["input_sha256"] = {
        "plan": _hash(plan_path), "collected": _hash(collected_path),
        "scorer_gold": _hash(scorer_gold), "score_report": _hash(score_report),
        "register": _hash(register),
        "diagnostic_records": _hash(diagnostic_run / "records.jsonl"),
        "diagnostic_predictions": _hash(diagnostic_run / "predictions.jsonl"),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as target:
        json.dump(report, target, ensure_ascii=False, indent=2)
        target.write("\n")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--score-report", type=Path, required=True)
    parser.add_argument("--scorer-gold", type=Path, required=True)
    parser.add_argument("--register", type=Path, required=True)
    parser.add_argument("--diagnostic-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(score_diagnostic_run(args.session, args.score_report, args.scorer_gold,
                               args.register, args.diagnostic_run, args.output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
