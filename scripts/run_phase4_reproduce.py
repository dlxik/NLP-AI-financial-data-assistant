"""Lệnh tái lập toàn trình GĐ4 (TV3 → TV5) xuất ``eval_summary`` và ``repro_manifest.json`` kèm SHA-256."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_phase4_c22_eval import run_eval  # noqa: E402


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def reproduce(
    *,
    facts_path: Path | None,
    wide_path: Path | None,
    config_path: Path,
    methods: tuple[str, ...],
    modes: tuple[str, ...],
    seeds: tuple[int, ...],
    repair_max_calls: int,
    sample_size: int | None,
    include_synthetic: bool,
    synthetic_only: bool,
    out_dir: Path,
    timeout_override: float | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    summary = run_eval(
        facts_path=facts_path,
        wide_path=wide_path,
        config_path=config_path,
        methods=methods,
        modes=modes,
        seeds=seeds,
        repair_max_calls=repair_max_calls,
        sample_size=sample_size,
        include_synthetic=include_synthetic,
        synthetic_only=synthetic_only,
        out_dir=out_dir,
        timeout_override=timeout_override,
        overwrite=overwrite,
    )
    artifacts: dict[str, dict[str, Any]] = {}
    for p in sorted(out_dir.iterdir()):
        if p.is_file() and p.name != "repro_manifest.json":
            artifacts[p.name] = {"size_bytes": p.stat().st_size, "sha256": _sha256(p)}

    manifest = {
        "manifest_version": "phase4-repro-1.0",
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "parameters": {
            "facts": str(facts_path) if facts_path else None,
            "wide_csv": str(wide_path) if wide_path else None,
            "config": str(config_path),
            "methods": list(methods),
            "modes": list(modes),
            "seeds": list(seeds),
            "repair_max_calls": repair_max_calls,
            "sample_size": sample_size,
            "include_synthetic": include_synthetic,
            "synthetic_only": synthetic_only,
        },
        "input_sha256": summary["input_sha256"],
        "output_artifacts": artifacts,
    }
    (out_dir / "repro_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Chạy tái lập một lệnh GĐ4 kèm manifest SHA-256.")
    parser.add_argument("--facts", default="data/snapshots/v1.0/fact_financials_vn30_v1.0.csv")
    parser.add_argument("--wide-csv", default="data/snapshots/v1.0/fact_financials_wide_v1.0.csv")
    parser.add_argument("--config", default="configs/llm.phase3.ollama.json")
    parser.add_argument("--methods", default="B0,C1,C2.2")
    parser.add_argument("--modes", default="first_pass,repair")
    parser.add_argument("--seeds", default="11")
    parser.add_argument("--repair-max-calls", type=int, default=3)
    parser.add_argument("--sample-size", type=int, default=None)
    parser.add_argument("--include-synthetic", action="store_true")
    parser.add_argument("--synthetic-only", action="store_true")
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--out-dir", default="runs/phase4/repro")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    manifest = reproduce(
        facts_path=Path(args.facts) if args.facts else None,
        wide_path=Path(args.wide_csv) if args.wide_csv else None,
        config_path=Path(args.config),
        methods=tuple(m.strip().upper() for m in args.methods.split(",") if m.strip()),
        modes=tuple(m.strip() for m in args.modes.split(",") if m.strip()),
        seeds=tuple(int(s.strip()) for s in args.seeds.split(",") if s.strip()),
        repair_max_calls=args.repair_max_calls,
        sample_size=args.sample_size,
        include_synthetic=args.include_synthetic,
        synthetic_only=args.synthetic_only,
        out_dir=Path(args.out_dir),
        timeout_override=args.timeout,
        overwrite=args.overwrite,
    )
    print(f"Đã xuất tái lập tại {args.out_dir} ({len(manifest['output_artifacts'])} tệp).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
