"""TV5: score a TV4-collected Phase 3 session without altering sealed Test/Gold.

Use a scorer-format Gold file prepared and reviewed separately from the sealed
source Gold. This script checks the sealed source hash against the run plan.
Reports must stay under ignored runs/ and are never overwritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RUNS = (ROOT / "runs").resolve()
sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.evaluation.io import load_gold, load_records
from fin_assistant.evaluation.phase3 import evaluate_phase3
from fin_assistant.evaluation.phase3_gold import convert_keeper_gold


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def _read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object: {path}")
    return data


def score_session(
    session: Path,
    handoff: Path,
    seal: Path,
    scorer_gold: Path,
    mapping_path: Path,
    *,
    pairs: Path | None = None,
    contrast_pairs: Path | None = None,
    output: Path | None = None,
    draws: int = 2000,
    seed: int = 20261207,
) -> Path:
    session = session.resolve()
    if not session.is_relative_to(RUNS):
        raise ValueError("session must be under runs/")
    destination = (output or (session / "tv5-score.json")).resolve()
    if not destination.is_relative_to(RUNS) or destination.exists():
        raise ValueError("output must be a new file under runs/")
    custody = _read(session / "custody.json")
    collection = _read(session / "collection.json")
    plan_path = session / "plan.json"
    collected_path = session / "collected.jsonl"
    if digest(plan_path) != custody.get("plan_sha256"):
        raise ValueError("plan hash differs from custody")
    if digest(collected_path) != collection.get("collected_sha256"):
        raise ValueError("collected log hash differs from collection record")
    plan = _read(plan_path)
    seal_data = _read(seal)
    if digest(handoff) != seal_data.get("handoff_sha256"):
        raise ValueError("handoff ZIP hash differs from seal")
    with ZipFile(handoff) as archive:
        question_bytes = archive.read("keeper/questions.json")
        gold_bytes = archive.read("keeper/gold.json")
    if hashlib.sha256(question_bytes).hexdigest() != seal_data.get("sealed_members_sha256", {}).get("keeper/questions.json"):
        raise ValueError("question member hash differs from seal")
    sealed_gold_hash = hashlib.sha256(gold_bytes).hexdigest()
    if sealed_gold_hash != seal_data.get("sealed_members_sha256", {}).get("keeper/gold.json"):
        raise ValueError("Gold member hash differs from seal")
    if sealed_gold_hash != plan.get("gold_sha256"):
        raise ValueError("sealed Gold hash differs from frozen plan")
    mapping = _read(mapping_path)
    if not mapping.get("reviewed_by"):
        raise ValueError("metric mapping has no reviewer")
    expected_scorer_gold = convert_keeper_gold(json.loads(question_bytes), json.loads(gold_bytes),
                                                mapping.get("metric_by_family", {}),
                                                overrides=mapping.get("overrides"),
                                                pp_source_scale_100=mapping.get("pp_source_scale_100", False))
    if load_records(scorer_gold) != expected_scorer_gold:
        raise ValueError("scorer Gold differs from sealed source and reviewed mapping")
    gold = load_gold(scorer_gold)
    collected = load_records(collected_path)
    pair_map = _read(pairs) if pairs else None
    contrast_map = _read(contrast_pairs) if contrast_pairs else None
    report = evaluate_phase3(gold, plan, collected, pairs=pair_map,
                             contrast_pairs=contrast_map, bootstrap_draws=draws, bootstrap_seed=seed)
    report["input_sha256"] = {
        "plan": digest(plan_path),
        "collected": digest(collected_path),
        "handoff": digest(handoff),
        "seal": digest(seal),
        "sealed_gold": sealed_gold_hash,
        "scorer_gold": digest(scorer_gold),
        "metric_mapping": digest(mapping_path),
        "pairs": digest(pairs) if pairs else None,
        "contrast_pairs": digest(contrast_pairs) if contrast_pairs else None,
    }
    report["scorer_code_sha256"] = {
        name: digest(ROOT / name) for name in (
            "src/fin_assistant/evaluation/models.py",
            "src/fin_assistant/evaluation/scorer.py",
            "src/fin_assistant/evaluation/phase3_gold.py",
            "src/fin_assistant/evaluation/phase3.py",
            "scripts/prepare_phase3_scorer_gold.py",
            "scripts/score_phase3.py",
        )
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as target:
        json.dump(report, target, ensure_ascii=False, indent=2)
        target.write("\n")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description="TV5 Phase 3 scoring; private runs only")
    parser.add_argument("--session", required=True, type=Path)
    parser.add_argument("--handoff", required=True, type=Path)
    parser.add_argument("--seal", required=True, type=Path)
    parser.add_argument("--scorer-gold", required=True, type=Path)
    parser.add_argument("--mapping", required=True, type=Path)
    parser.add_argument("--pairs", type=Path, help="Optional private pair_id -> [question_id, question_id] JSON")
    parser.add_argument("--contrast-pairs", type=Path,
                        help="Optional private contrast-pair JSON; Gold outcomes must differ")
    parser.add_argument("--output", type=Path, help="New report path under runs/ (default: session/tv5-score.json)")
    parser.add_argument("--draws", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=20261207)
    args = parser.parse_args()
    result = score_session(args.session, args.handoff, args.seal, args.scorer_gold, args.mapping,
                           pairs=args.pairs, contrast_pairs=args.contrast_pairs,
                           output=args.output, draws=args.draws, seed=args.seed)
    print(f"TV5 aggregate report: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
