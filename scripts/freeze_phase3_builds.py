"""Đóng băng prompt & tạo manifest SHA-256 cho các bản build B0, A, B, C (GĐ3 — TV3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from fin_assistant.pipelines.methods import (
    METHOD_A_SYSTEM_PROMPT,
    METHOD_B_SYSTEM_PROMPT,
)


ROOT = Path(__file__).resolve().parents[1]

# Bản đóng băng chính thức của TV2 cho B0 và Phương pháp C trong GĐ3 (khớp scripts/freeze_tv2.py).
TV2_FROZEN_BUILDS: dict[str, dict[str, Any]] = {
    "B0": {
        "method": "B0",
        "version": "b0-1.2",
        "artifact": {
            "path": "artifacts/tv2/b0-1.2.zip",
            "sha256": "98b7f5a6fd13c0dc1af8e8b5be697f2f00c70a141d207015572a4f19d17c5370",
        },
    },
    "C": {
        "method": "C",
        "version": "c-1.0",
        "artifact": {
            "path": "artifacts/tv2/c-1.0.zip",
            "sha256": "c035af9b3172d932aa23f8da572156daa7d5d006161ce4dc93fa62872fb87ee3",
        },
        "prompt": {
            "path": "configs/prompts/method_c_v1.txt",
            "version": "c-prompt-1.0",
            "sha256": "29730ab6151a44f3a030b70fbfb0499ff5949dd4e8bc86815e0acb87c265dbb5",
        },
    },
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _clone_tv2_build(method: str) -> dict[str, Any]:
    """Trả về bản build đóng băng của TV2 (ưu tiên đọc artifacts/tv2/manifest.json nếu đã dựng cục bộ)."""
    spec = TV2_FROZEN_BUILDS[method]
    tv2_manifest_path = ROOT / "artifacts" / "tv2" / "manifest.json"
    if tv2_manifest_path.is_file():
        tv2_manifest = json.loads(tv2_manifest_path.read_text(encoding="utf-8"))
        for item in tv2_manifest.get("builds", []):
            if item.get("method") == method and (ROOT / item["artifact"]["path"]).is_file():
                spec = item
                break

    entry: dict[str, Any] = {
        "method": spec["method"],
        "version": spec["version"],
        "artifact": dict(spec["artifact"]),
    }
    artifact_file = ROOT / spec["artifact"]["path"]
    if artifact_file.is_file() and sha256_file(artifact_file) != spec["artifact"]["sha256"]:
        raise ValueError(f"Hash không khớp cho artifact {spec['artifact']['path']}")
    if "prompt" in spec:
        prompt_spec = dict(spec["prompt"])
        entry["prompt"] = {
            "path": prompt_spec["path"],
            "version": prompt_spec.get("version", "c-prompt-1.0"),
            "sha256": prompt_spec["sha256"],
        }
        prompt_file = ROOT / entry["prompt"]["path"]
        if prompt_file.is_file() and sha256_file(prompt_file) != entry["prompt"]["sha256"]:
            raise ValueError(f"Hash không khớp cho prompt {entry['prompt']['path']}")
    return entry


def freeze_phase3_builds(
    *,
    prompts_dir: Path = ROOT / "configs" / "prompts",
    config_path: Path = ROOT / "configs" / "llm.phase3.ollama.json",
    manifest_out: Path = ROOT / "configs" / "phase3_builds_manifest.json",
) -> dict[str, Any]:
    """Xuất manifest đóng băng B0/A/B/C: giữ nguyên B0/C của TV2 và đóng băng A/B của TV3."""
    prompts_dir.mkdir(parents=True, exist_ok=True)
    prompt_map = {
        "A": (prompts_dir / "method_a_v1.txt", METHOD_A_SYSTEM_PROMPT),
        "B": (prompts_dir / "method_b_v1.txt", METHOD_B_SYSTEM_PROMPT),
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

    llm_artifact = ROOT / "src" / "fin_assistant" / "pipelines" / "phase3_runner.py"

    builds: list[dict[str, Any]] = [_clone_tv2_build("B0")]
    for method in ("A", "B"):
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
    c_build = _clone_tv2_build("C")
    c_build["llm"] = dict(shared_llm)
    builds.append(c_build)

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
