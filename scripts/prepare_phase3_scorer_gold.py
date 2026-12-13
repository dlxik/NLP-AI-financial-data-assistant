"""Build TV5 scorer Gold from a sealed TV4 handoff and reviewed metric mapping.

Never changes the sealed ZIP. Output is private and must be under ignored runs/.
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

from fin_assistant.evaluation.phase3_gold import convert_keeper_gold


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def prepare(handoff: Path, seal: Path, mapping_path: Path, output: Path) -> Path:
    output = output.resolve()
    if not output.is_relative_to(RUNS) or output.exists():
        raise ValueError("output must be a new file under runs/")
    seal_data = json.loads(seal.read_text(encoding="utf-8"))
    if digest(handoff.read_bytes()) != seal_data["handoff_sha256"]:
        raise ValueError("handoff ZIP hash differs from seal")
    with ZipFile(handoff) as archive:
        names = archive.namelist()
        if len(names) != 4 or set(names) != {
            "keeper/questions.json", "keeper/gold.json",
            "runner/questions.for-runner.json", "manifest.json",
        }:
            raise ValueError("unexpected ZIP members")
        members = {}
        if set(seal_data["sealed_members_sha256"]) != {
            "keeper/questions.json", "keeper/gold.json", "runner/questions.for-runner.json"
        }:
            raise ValueError("unexpected sealed member list")
        for name, expected in seal_data["sealed_members_sha256"].items():
            data = archive.read(name)
            if digest(data) != expected:
                raise ValueError(f"sealed member hash differs: {name}")
            members[name] = json.loads(data)
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    if not mapping.get("reviewed_by") or not mapping.get("metric_by_family"):
        raise ValueError("metric mapping requires reviewer and family metrics")
    rows = convert_keeper_gold(members["keeper/questions.json"], members["keeper/gold.json"],
                               mapping["metric_by_family"], overrides=mapping.get("overrides"),
                               pp_source_scale_100=mapping.get("pp_source_scale_100", False))
    if len(rows) != seal_data["test_count"]:
        raise ValueError("converted Gold count differs from seal")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as target:
        json.dump(rows, target, ensure_ascii=False, indent=2)
        target.write("\n")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare private scorer Gold after metric policy review")
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--seal", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(f"Private scorer Gold: {prepare(args.handoff, args.seal, args.mapping, args.output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
