"""Chạy B0 từ gói đóng băng ``b0-1.2.zip`` trong tiến trình riêng, không dùng ``src/`` của repo.

``src/`` và gói đóng băng cùng tên ``fin_assistant`` nên không thể nạp cả hai trong một tiến trình.
Tiến trình con chỉ nạp gói, đọc câu hỏi (không có Gold) và trả đầu ra theo Output Contract.

    python scripts/b0_frozen.py --zip artifacts/tv2/b0-1.2.zip --facts <snapshot>.csv \
        --questions <questions.for-runner.json hoặc gói .zip> --out runs/<thư mục mới>

Thư mục ra dùng được ngay với ``scripts/score_phase4.py --dev-run``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B0_SHA256 = "1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd"
DEFAULT_ZIP = ROOT / "artifacts/tv2/b0-1.2.zip"
COMPANIES = ROOT / "data/reference/vn30_constituents_2026-11-27.csv"
# Bỏ PYTHONPATH và thư mục script nhưng giữ thư viện cài theo người dùng (``-I`` tắt cả phần này).
# ``-P`` chỉ có từ Python 3.11; worker luôn kiểm gói được nạp nằm trong ZIP.
ISOLATION = ["-E", "-P"] if sys.version_info >= (3, 11) else ["-E"]


def check_zip(path: Path) -> str:
    """Trả SHA-256 của gói; dừng nếu không phải bản nhóm đã chốt."""
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if digest != B0_SHA256:
        raise ValueError(f"Gói B0 không phải bản đóng băng đã chốt: {digest}")
    return digest


def run_frozen(questions: list[dict], facts: Path, *, zip_path: Path = DEFAULT_ZIP,
               companies: Path = COMPANIES) -> list[dict]:
    """Mỗi câu một dòng ``{question_id, output, latency_ms}``, đúng thứ tự câu hỏi."""
    check_zip(zip_path)
    payload = {"zip": str(Path(zip_path).resolve()), "facts": str(Path(facts).resolve()),
               "companies": str(Path(companies).resolve()),
               "questions": [{k: q[k] for k in ("question_id", "question", "question_date")} for q in questions]}
    done = subprocess.run([sys.executable, *ISOLATION, "-W", "ignore", str(Path(__file__).resolve()), "--worker"],
                          input=json.dumps(payload).encode(), capture_output=True, check=False)
    if done.returncode:
        raise RuntimeError("B0 đóng băng dừng lỗi: " + done.stderr.decode("utf-8", "replace")[-2000:])
    rows = json.loads(done.stdout)
    if [r["question_id"] for r in rows] != [q["question_id"] for q in questions]:
        raise ValueError("Thiếu hoặc sai thứ tự câu trả lời của B0 đóng băng")
    return rows


def _worker() -> None:
    payload = json.loads(sys.stdin.buffer.read())
    sys.path.insert(0, payload["zip"])
    import fin_assistant

    if not Path(fin_assistant.__file__).is_relative_to(payload["zip"]):
        raise RuntimeError(f"Nạp nhầm mã nguồn: {fin_assistant.__file__}")
    import pandas as pd
    from fin_assistant.b0.output import answer_contract
    from fin_assistant.b0.system import B0System
    from fin_assistant.etl.semantic_adapter import build_fact_store

    store = build_fact_store(pd.read_csv(payload["facts"], low_memory=False),
                             pd.read_csv(payload["companies"], dtype={"ticker": str}))
    b0, rows = B0System(store, policy="default"), []
    for q in payload["questions"]:
        start = time.perf_counter()
        out = answer_contract(b0, q["question"], question_id=q["question_id"], question_date=q["question_date"])
        rows.append({"question_id": q["question_id"], "output": out.to_dict(),
                     "latency_ms": (time.perf_counter() - start) * 1000})
    sys.stdout.buffer.write(json.dumps(rows, ensure_ascii=False, allow_nan=False).encode())


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy B0 đóng băng; chỉ đọc câu hỏi, không đọc Gold.")
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--facts", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not args.out.resolve().is_relative_to((ROOT / "runs").resolve()):
        parser.error("Thư mục ra phải nằm dưới runs/")
    if args.questions.suffix == ".zip":
        with zipfile.ZipFile(args.questions) as zf:
            raw = zf.read("questions.for-runner.json")
    else:
        raw = args.questions.read_bytes()
    rows = run_frozen(json.loads(raw), args.facts, zip_path=args.zip)
    args.out.mkdir(parents=True, exist_ok=False)
    logs = {"predictions": [r["output"] for r in rows],
            "per_step_traces": [{"question_id": r["question_id"], "error_type": None, "num_llm_calls": 0,
                                 "latency_ms": r["latency_ms"]} for r in rows]}
    for name, records in logs.items():
        with (args.out / f"{name}_b0_first_pass.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(json.dumps(rec, ensure_ascii=False) + "\n" for rec in records)
    summary = {"question_count": len(rows), "runs": [{"method": "B0", "mode": "first_pass", "seed": None}],
               "input_sha256": {"b0_zip": B0_SHA256,
                                "facts": hashlib.sha256(args.facts.read_bytes()).hexdigest(),
                                "questions": hashlib.sha256(raw).hexdigest()}}
    (args.out / "eval_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    _worker() if sys.argv[1:] == ["--worker"] else main()
