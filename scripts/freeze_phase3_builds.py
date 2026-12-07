"""Đóng băng prompt & tạo manifest SHA-256 cho các bản build B0, A, B, C (GĐ3 — TV3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from fin_assistant.pipelines.methods import (
    METHOD_A_SYSTEM_PROMPT,
    METHOD_B_SYSTEM_PROMPT,
    METHOD_C_SYSTEM_PROMPT,
)


ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def freeze_phase3_builds(
    *,
    prompts_dir: Path = ROOT / "configs" / "prompts",
    config_path: Path = ROOT / "configs" / "llm.phase3.ollama.json",
    manifest_out: Path = ROOT / "configs" / "phase3_builds_manifest.json",
) -> dict[str, Any]:
    prompts_dir.mkdir(parents=True, exist_ok=True)
    prompt_map = {
        "A": (prompts_dir / "method_a_v1.txt", METHOD_A_SYSTEM_PROMPT),
        "B": (prompts_dir / "method_b_v1.txt", METHOD_B_SYSTEM_PROMPT),
        "C": (prompts_dir / "method_c_v1.txt", METHOD_C_SYSTEM_PROMPT),
    }
    for path, content in prompt_map.values():
        path.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")

    llm_cfg = json.loads(config_path.read_text(encoding="utf-8"))
    shared_llm = {
        "provider": llm_cfg["provider"],
        "model": llm_cfg["model"],
        "model_version": llm_cfg.get("model_version", llm_cfg["model"]),
        "api_version": llm_cfg["api_version"],
        "temperature": llm_cfg["temperature"],
        "max_output_tokens": llm_cfg["max_tokens"],
    }

    b0_artifact = ROOT / "src" / "fin_assistant" / "b0" / "system.py"
    llm_artifact = ROOT / "src" / "fin_assistant" / "pipelines" / "phase3_runner.py"

    builds = [
        {
            "method": "B0",
            "version": "b0-1.1",
            "artifact": {
                "path": b0_artifact.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(b0_artifact),
            },
        }
    ]
    for method in ("A", "B", "C"):
        p_path = prompt_map[method][0]
        builds.append(
            {
                "method": method,
                "version": f"{method.lower()}-phase3-v1.0",
                "artifact": {
                    "path": llm_artifact.relative_to(ROOT).as_posix(),
                    "sha256": sha256_file(llm_artifact),
                },
                "prompt": {
                    "path": _display_path(p_path),
                    "sha256": sha256_file(p_path),
                },
                "llm": dict(shared_llm),
            }
        )

    manifest = {
        "version": 1,
        "status": "frozen_tv3_builds_awaiting_phase3_acceptance",
        "llm_config": {
            "path": config_path.relative_to(ROOT).as_posix(),
            "sha256": sha256_file(config_path),
        },
        "seeds": [11, 22, 33],
        "repair_max_calls": 3,
        "builds": builds,
    }
    manifest_out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    out = freeze_phase3_builds()
    print(json.dumps(out, ensure_ascii=False, indent=2))
