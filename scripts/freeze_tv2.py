"""Đóng băng B0 và Phương pháp C (TV2, Giai đoạn 3) thành artifact bất biến có hash.

Mỗi build là một gói zip **tất định** (thứ tự file cố định, mốc thời gian cố định, xuống dòng LF) gồm
bao đóng import tĩnh của ``fin_assistant`` tính từ điểm vào của phương pháp + ``FREEZE.json``. Gói
import được trực tiếp: ``PYTHONPATH=artifacts/tv2/b0-1.2.zip python -c "import fin_assistant.b0"``.

Đầu ra (``artifacts/tv2/``):

* ``b0-<ver>.zip``, ``c-<ver>.zip`` — artifact cho mục ``builds[].artifact`` của
  ``benchmark/phase3/config.template.json``;
* ``manifest.json`` — version, hash từng gói/từng file nguồn, RuleConfig, khối ``builds`` điền sẵn cho
  config GĐ3 (phần LLM của C để trống: nhóm chốt chung cho A/B/C).

Prompt chính thức của C nằm trong repo tại ``configs/prompts/method_c_v1.txt`` (TV3 dùng khi khóa
``runs/phase3-config.json``); SHA-256 trùng ``PROMPT_SHA256`` ghi trong mỗi output C. ``--check`` kiểm tra
file này còn khớp ``SYSTEM_PROMPT`` của mã nguồn.

Dùng::

    python scripts/freeze_tv2.py            # build + ghi manifest
    python scripts/freeze_tv2.py --check    # dựng lại trong bộ nhớ, so với manifest/artifact đã ghi

``--check`` bỏ qua phiên bản thư viện (``built_with``) ghi trong FREEZE.json, vì giá trị này phụ thuộc
môi trường build; hash zip khi build mới vẫn phụ thuộc nó.
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import hashlib
import io
import json
import sys
import zipfile
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from fin_assistant.b0.output import B0_VERSION  # noqa: E402
from fin_assistant.b0.parser import ROE_CLARIFY_METRIC  # noqa: E402
from fin_assistant.method_c import (  # noqa: E402
    C_EXECUTOR_VERSION,
    C_LANGUAGE_VERSION,
    PROMPT_SHA256,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
)
from fin_assistant.semantic.rules import DEFAULT_RULES  # noqa: E402

PKG = "fin_assistant"
OUT_DIR = ROOT / "artifacts" / "tv2"
PROMPT_FILE = ROOT / "configs" / "prompts" / "method_c_v1.txt"
C_VERSION = "c-1.0"
RUNNER = "fin_assistant.pipelines.phase3_runner"
ENTRIES = {
    "B0": ["fin_assistant.b0", "fin_assistant.b0.output", "fin_assistant.b0.system", RUNNER],
    "C": ["fin_assistant.method_c", RUNNER],
}
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


# --------------------------------------------------------------------------- bao đóng import

def _module_file(mod: str) -> Path | None:
    base = SRC.joinpath(*mod.split("."))
    if (base / "__init__.py").is_file():
        return base / "__init__.py"
    if base.with_suffix(".py").is_file():
        return base.with_suffix(".py")
    return None


def _imports(mod: str, path: Path) -> set[str]:
    """Mọi module ``fin_assistant.*`` được import (kể cả import trễ trong hàm)."""
    is_pkg = path.name == "__init__.py"
    package = mod if is_pkg else mod.rpartition(".")[0]
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        if isinstance(node, ast.Import):
            found.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                base = ".".join(parts[: len(parts) - node.level + 1])
                target = f"{base}.{node.module}" if node.module else base
            else:
                target = node.module or ""
            found.add(target)
            found.update(f"{target}.{a.name}" for a in node.names)  # "from pkg import submodule"
    return {m for m in found if m == PKG or m.startswith(PKG + ".")}


def closure(entries: list[str]) -> dict[str, Path]:
    """module → file, gồm cả ``__init__`` của mọi package cha."""
    seen: dict[str, Path] = {}
    todo = list(entries)
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        path = _module_file(mod)
        if path is None:
            continue  # tên được import là thuộc tính, không phải module
        seen[mod] = path
        parts = mod.split(".")
        todo.extend(".".join(parts[:i]) for i in range(1, len(parts)))
        todo.extend(_imports(mod, path))
    return seen


# --------------------------------------------------------------------------- gói tất định

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalised(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def _dependency_pins() -> dict[str, str]:
    pins = {"python_requires": ">=3.10"}
    for dist in ("pandas", "numpy"):
        try:
            pins[dist] = metadata.version(dist)
        except metadata.PackageNotFoundError:  # pragma: no cover
            pins[dist] = "not-installed"
    return pins


def build_info(method: str, pins: dict | None = None) -> dict:
    common = {
        "rule_config": dataclasses.asdict(DEFAULT_RULES),
        "built_with": _dependency_pins() if pins is None else pins,
        "runner": RUNNER,
    }
    if method == "B0":
        return {"method": "B0", "version": B0_VERSION, "policy": "default",
                "roe_clarification_metric": ROE_CLARIFY_METRIC, **common}
    return {"method": "C", "version": C_VERSION, "language": C_LANGUAGE_VERSION, "executor": C_EXECUTOR_VERSION,
            "prompt_version": PROMPT_VERSION, "prompt_sha256": PROMPT_SHA256, "shares_executor_with": B0_VERSION,
            **common}


def build_bundle(method: str, pins: dict | None = None) -> tuple[bytes, dict]:
    """``pins`` thay cho phiên bản thư viện của môi trường hiện tại (mặc định: đọc từ môi trường)."""
    files = closure(ENTRIES[method])
    contents = {f"{p.relative_to(SRC).as_posix()}": _normalised(p) for p in files.values()}
    info = build_info(method, pins)
    info["files"] = {name: _sha(data) for name, data in sorted(contents.items())}
    contents["FREEZE.json"] = (json.dumps(info, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name in sorted(contents):
            zi = zipfile.ZipInfo(name, date_time=_ZIP_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zi.create_system = 3
            zf.writestr(zi, contents[name], compresslevel=9)
    return buf.getvalue(), info


def build_all() -> tuple[dict[str, bytes], dict]:
    b0_zip, b0_info = build_bundle("B0")
    c_zip, c_info = build_bundle("C")
    assert _sha(prompt_bytes()) == PROMPT_SHA256
    names = {"B0": f"b0-{B0_VERSION.removeprefix('b0-')}.zip", "C": f"{C_VERSION}.zip",
             }
    rel = lambda n: f"artifacts/tv2/{n}"  # noqa: E731 — đường dẫn tương đối gốc repo, như config GĐ3
    outputs = {names["B0"]: b0_zip, names["C"]: c_zip}
    manifest = {
        "version": 1,
        "owner": "TV2",
        "status": "frozen_after_dev_tuning",
        "note": "Hash tính trên nội dung đã chuẩn hóa LF; build lại bằng scripts/freeze_tv2.py cho cùng kết quả.",
        "builds": [
            {"method": "B0", "version": B0_VERSION,
             "artifact": {"path": rel(names["B0"]), "sha256": _sha(b0_zip)}},
            {"method": "C", "version": C_VERSION,
             "artifact": {"path": rel(names["C"]), "sha256": _sha(c_zip)},
             "prompt": {"path": PROMPT_FILE.relative_to(ROOT).as_posix(), "sha256": PROMPT_SHA256,
                        "version": PROMPT_VERSION},
             "llm": {"provider": None, "model": None, "model_version": None, "api_version": None,
                     "temperature": 0, "max_output_tokens": 1024}},
        ],
        "components": {"B0": {k: v for k, v in b0_info.items() if k != "files"},
                       "C": {k: v for k, v in c_info.items() if k != "files"}},
        "files": {"B0": b0_info["files"], "C": c_info["files"]},
    }
    return outputs, manifest


def prompt_bytes() -> bytes:
    return SYSTEM_PROMPT.encode("utf-8")


def _manifest_bytes(manifest: dict) -> bytes:
    return (json.dumps(manifest, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _recorded_pins(path: Path) -> dict | None:
    """Khối ``built_with`` ghi trong FREEZE.json của artifact; None nếu không đọc được."""
    try:
        with zipfile.ZipFile(path) as zf:
            pins = json.loads(zf.read("FREEZE.json")).get("built_with")
    except (zipfile.BadZipFile, KeyError, ValueError, OSError):
        return None
    return pins if isinstance(pins, dict) else None


def check(out_dir: Path) -> list[str]:
    """So mã nguồn hiện tại với bản đóng băng.

    Phiên bản thư viện (``built_with`` trong FREEZE.json) phụ thuộc môi trường build nên không được so:
    mỗi artifact được dựng lại với đúng ``built_with`` nó đã ghi, rồi so từng byte. Mọi khác biệt
    khác (mã nguồn, RuleConfig, version, cách đóng gói) vẫn bị phát hiện.
    """
    _, manifest = build_all()
    problems: list[str] = []
    if not PROMPT_FILE.is_file() or PROMPT_FILE.read_bytes() != prompt_bytes():
        problems.append(f"{PROMPT_FILE.relative_to(ROOT).as_posix()} không khớp SYSTEM_PROMPT (chạy lại freeze_tv2.py)")
    old_path = out_dir / "manifest.json"
    if not old_path.is_file():
        return [f"thiếu {old_path}"]
    old = json.loads(old_path.read_text(encoding="utf-8"))
    for method in ("B0", "C"):
        before, now = old.get("files", {}).get(method, {}), manifest["files"][method]
        for name in sorted(set(before) | set(now)):
            if before.get(name) != now.get(name):
                state = "mới" if name not in before else ("bị xóa" if name not in now else "đã đổi")
                problems.append(f"{method}: {name} {state} so với bản đóng băng")
        for key in ("version",):
            if old["components"][method].get(key) != manifest["components"][method].get(key):
                problems.append(f"{method}: {key} đổi")
    for build in manifest["builds"]:
        name = Path(build["artifact"]["path"]).name
        path = out_dir / name
        if not path.is_file():
            problems.append(f"thiếu artifact {path}")
            continue
        data, _ = build_bundle(build["method"], _recorded_pins(path))
        if path.read_bytes() != data:
            problems.append(f"artifact {name} khác bản dựng lại")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="chỉ kiểm tra, không ghi")
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    args = ap.parse_args(argv)
    if args.check:
        problems = check(args.out)
        for p in problems:
            print("✗", p)
        print("OK — mã nguồn khớp bản đóng băng" if not problems else f"{len(problems)} khác biệt")
        return 1 if problems else 0
    outputs, manifest = build_all()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in outputs.items():
        (args.out / name).write_bytes(data)
    PROMPT_FILE.parent.mkdir(parents=True, exist_ok=True)
    PROMPT_FILE.write_bytes(prompt_bytes())
    (args.out / "manifest.json").write_bytes(_manifest_bytes(manifest))
    for b in manifest["builds"]:
        print(f"{b['method']:3} {b['version']:8} {b['artifact']['path']}  {b['artifact']['sha256']}"
              f"  ({len(manifest['files'][b['method']])} file nguồn)")
    print(f"C   prompt   {manifest['builds'][1]['prompt']['path']}  {PROMPT_SHA256}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
