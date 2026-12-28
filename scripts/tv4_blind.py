"""Phase 4 question-only runner. Never reads Gold or the TV5 answer sheet."""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import zipfile
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import b0_frozen
from fin_assistant.b0.output import answer_contract
from fin_assistant.b0.system import B0System
from fin_assistant.c22.demo_service import build_synthetic_demo_store
from fin_assistant.c22.pipeline import MethodC22
from fin_assistant.etl.pilot_etl import DEFAULT_VN30_PATH, load_vn30_reference
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.method_c.pipeline import MethodC
from fin_assistant.method_c.v21 import VERSION
from fin_assistant.pipelines.config import LLMConfig, load_llm_config
from fin_assistant.pipelines.contract import validate_output_contract
from fin_assistant.pipelines.llm_client import MockLLMClient, create_llm_client
from fin_assistant.pipelines.phase3_runner import build_protocol_record, run_result_to_protocol_record

FILES = ("plan.json", "custody.json", "collected.jsonl", "collection.json")
SEEDS = (11, 22, 33)
PROTOCOL = "tv4-gd4-2"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()


def save(path, obj):
    with path.open("xb") as f:
        f.write(encode(obj))


def read(path):
    return json.loads(path.read_bytes())


def code_hash():
    paths = [Path(__file__).resolve(), ROOT / "scripts/tv4_score_view.py",
             ROOT / "scripts/b0_frozen.py",
             *sorted((ROOT / "src/fin_assistant").rglob("*.py"))]
    return hashlib.sha256(encode({p.relative_to(ROOT).as_posix(): sha(p) for p in paths})).hexdigest()


def scorer_files():
    root = ROOT / "src/fin_assistant"
    names = ["evaluation/" + f + ".py" for f in
             ("scorer", "warnings", "models", "phase3", "phase4_policy")]
    files = {"src/fin_assistant/" + name: sha(root / name) for name in names + ["pipelines/contract.py"]}
    files["scripts/score_phase4.py"] = sha(ROOT / "scripts/score_phase4.py")
    return files


def scorer_hash():
    manifest = json.dumps(scorer_files(), sort_keys=True, separators=(",", ":")) + "\n"
    return hashlib.sha256(manifest.encode()).hexdigest()


def schedule(questions):
    if not isinstance(questions, list) or len(questions) != 36:
        raise ValueError("Expected 36 questions")
    ids, texts = set(), set()
    jobs = []
    for q in questions:
        if not isinstance(q, dict) or set(q) != {"question_id", "question", "question_date"}:
            raise ValueError("Only runner questions are allowed")
        qid = q["question_id"]
        text = q["question"].strip()
        date.fromisoformat(q["question_date"])
        if not re.fullmatch(r"[A-Za-z0-9_-]+", qid) or not text or qid in ids or text in texts:
            raise ValueError("Invalid or duplicate question")
        ids.add(qid)
        texts.add(text)
        for method in ("B0", "C2.1", "C2.2"):
            mode = "first_pass" if method == "B0" else "repair"
            for run, seed in enumerate(SEEDS[:1] if method == "B0" else SEEDS, 1):
                jobs.append(dict(job_id=f"{method}.{mode}.{seed}.{qid}", question_id=qid,
                                 method=method, mode=mode, seed=seed, run=run,
                                 max_llm_calls=0 if method == "B0" else 3))
    return jobs


def manifest(questions, facts, config, b0_zip):
    return dict(b0=b0_frozen.check_zip(b0_zip), questions=sha(questions), snapshot=sha(facts), config=sha(config),
                companies=sha(ROOT / DEFAULT_VN30_PATH), code=code_hash(), rules=sha(ROOT / "configs/rules.v1.json"),
                schedule=hashlib.sha256(encode(schedule(read(questions)))).hexdigest())


def check_lock(lock, hashes):
    if lock.get("stage") != "approved" or lock.get("hashes") != hashes:
        raise ValueError("Not approved or build/input hashes changed")
    for key in ("gold_sha256", "scorer_sha256", "decision_sha256"):
        if not re.fullmatch("[a-f0-9]{64}", lock.get(key) or "") or lock[key] == "0" * 64:
            raise ValueError("Missing keeper digest: " + key)
    if any(lock.get(k) is not True for k in ("tv5_reviewed", "dev_passed", "snapshot_confirmed")):
        raise ValueError("Incomplete gate")
    if lock["scorer_sha256"] != scorer_hash():
        raise ValueError("Scorer files changed")


def collect(job, raw):
    if any(raw[k] != v for k, v in job.items() if k != "max_llm_calls"):
        raise ValueError("Job identity mismatch")
    n = raw["execution_meta"]["num_llm_calls"]
    if type(n) is not int or not int(job["method"] != "B0") <= n <= job["max_llm_calls"]:
        raise ValueError("Call budget violation")
    output = raw["output"]
    if raw["error_type"]:
        if output is not None:
            raise ValueError("Failed job with output")
        status = "execution_error"
    else:
        if not isinstance(output, dict) or output.get("question_id") != job["question_id"]:
            raise ValueError("Output identity mismatch")
        if output.get("pipeline") != job["method"]:
            raise ValueError("Pipeline mismatch")
        status = "invalid_record" if validate_output_contract(output) else "collected"
    return {**job, **raw, "collection_status": status}


def verify(folder, *, before_packaging=False):
    plan = read(folder / "plan.json")
    custody = read(folder / "custody.json")
    summary = read(folder / "collection.json")
    for name in ("plan.json", "custody.json", "collected.jsonl", "raw.jsonl", "details.jsonl"):
        if sha(folder / name) != summary["sha256"][name]:
            raise ValueError("Hash mismatch: " + name)
    jobs = plan["jobs"]
    expected = {"tv4-gd4-1": 468, PROTOCOL: 252}.get(plan["version"])
    if (len(jobs) != expected or len({j["job_id"] for j in jobs}) != expected
            or hashlib.sha256(encode(jobs)).hexdigest() != custody["hashes"]["schedule"]):
        raise ValueError("Schedule mismatch")
    counts = Counter()
    with (folder / "raw.jsonl").open("rb") as raw, (folder / "collected.jsonl").open("rb") as rows, \
            (folder / "details.jsonl").open("rb") as details:
        for job, a, b in zip(jobs, raw, rows, strict=True):
            record = collect(job, json.loads(a))
            if record != json.loads(b):
                raise ValueError("Collection mismatch")
            if job["method"] != "B0":
                detail = json.loads(next(details, b"{}"))
                if (detail.get("run_id") != job["job_id"] or detail.get("seed") != job["seed"]
                        or detail.get("pipeline_name") != job["method"]
                        or detail.get("num_llm_calls") != record["execution_meta"]["num_llm_calls"]):
                    raise ValueError("Detail log mismatch")
            counts[record["collection_status"]] += 1
        if next(details, None) is not None:
            raise ValueError("Extra detail rows")
    if dict(counts) != summary["counts"] or summary["kind"] != custody["kind"]:
        raise ValueError("Summary mismatch")
    if plan["kind"] != custody["kind"] or plan["kind"] not in ("synthetic", "live"):
        raise ValueError("Session kind mismatch")
    package = folder / (plan["kind"] + "-tv5.zip")
    if not before_packaging:
        if sha(package) != package.with_suffix(".zip.sha256").read_text().split()[0]:
            raise ValueError("Archive hash mismatch")
        with zipfile.ZipFile(package) as z:
            if tuple(z.namelist()) != FILES or any(z.read(k) != (folder / k).read_bytes() for k in FILES):
                raise ValueError("Archive content mismatch")
    return summary


class AttemptClient:
    """Track calls even when a network timeout prevents creation of a run log."""
    def __init__(self, client):
        self.client = client
        self.responses = []

    def generate(self, system_prompt, user_prompt, config):
        try:
            response = self.client.generate(system_prompt, user_prompt, config)
        except (RuntimeError, urllib.error.URLError) as exc:
            if isinstance(getattr(exc, "reason", None), TimeoutError) or (
                str(exc).startswith("LLM API call failed after retries:") and
                ("timed out" in str(exc).lower() or "timeout" in str(exc).lower())
            ):
                raise TimeoutError("LLM request timed out") from exc
            raise
        self.responses.append(response)
        return response


def run_llm(job, q, method, client, config):
    client.responses.clear()
    started = time.perf_counter()
    try:
        result = method.run_question(
            question_id=q["question_id"], question_text=q["question"], question_date=q["question_date"],
            run_id=job["job_id"], seed_override=job["seed"],
            max_repair_calls_override=job["max_llm_calls"] - 1)
    except TimeoutError:
        previous = client.responses
        record = build_protocol_record(
            job=job, raw_response="\n".join(r.text for r in previous), output_dict=None,
            error_type="timeout", latency_ms=(time.perf_counter() - started) * 1000,
            num_llm_calls=len(previous) + 1, prompt_tokens=sum(r.prompt_tokens for r in previous),
            completion_tokens=sum(r.completion_tokens for r in previous))
        record["execution_meta"]["usage_incomplete"] = True
        detail = dict(run_id=job["job_id"], pipeline_name=job["method"], seed=job["seed"],
                      question_id=job["question_id"], error_type="timeout",
                      timeout_sec=config.timeout_sec, **record["execution_meta"])
        return record, detail
    return run_result_to_protocol_record(job, result, config), result.log_record.to_dict()


def execute(folder, questions, store, config, client, kind, hashes, lock_sha=None, b0_rows=None):
    if kind == "live" and b0_rows is None:
        raise ValueError("Live session requires frozen B0 outputs")
    jobs = schedule(questions)
    if hashes["schedule"] != hashlib.sha256(encode(jobs)).hexdigest():
        raise ValueError("Plan changed")
    by_id = {q["question_id"]: q for q in questions}
    folder.mkdir(parents=True, exist_ok=False)
    save(folder / "plan.json", dict(version=PROTOCOL, kind=kind, jobs=jobs, question_count=36))
    save(folder / "custody.json", dict(kind=kind, hashes=hashes, lock_sha256=lock_sha,
         started_utc=datetime.now(timezone.utc).isoformat(), python=sys.version, model=config.model,
         timeout_sec=config.timeout_sec, scorer_sha256=scorer_hash()))
    # Phiên thật dùng đầu ra của gói B0 đóng băng; mã B0 trong src/ chỉ phục vụ chạy giả lập.
    frozen = {r["question_id"]: r for r in b0_rows} if b0_rows is not None else None
    b0 = B0System(store, policy="default") if frozen is None else None
    client = AttemptClient(client)
    c21 = MethodC(config, client, store, language_version=VERSION)
    c21.pipeline_name = "C2.1"
    methods = {"C2.1": c21, "C2.2": MethodC22(config, client, store)}
    counts = Counter()
    with (folder / "raw.jsonl").open("xb") as raw, (folder / "collected.jsonl").open("xb") as rows, \
            (folder / "details.jsonl").open("xb") as details:
        for job in jobs:
            q = by_id[job["question_id"]]
            if job["method"] == "B0":
                if frozen is not None:
                    output, latency = (frozen[q["question_id"]][k] for k in ("output", "latency_ms"))
                else:
                    start = time.perf_counter()
                    output = answer_contract(b0, q["question"], question_id=q["question_id"],
                                             question_date=q["question_date"]).to_dict()
                    latency = (time.perf_counter() - start) * 1000
                record = build_protocol_record(job=job, raw_response=output.get("message") or "",
                    output_dict=output, error_type=None, latency_ms=latency,
                    num_llm_calls=0, prompt_tokens=0, completion_tokens=0)
            else:
                record, detail = run_llm(job, q, methods[job["method"]], client, config)
                details.write(encode(detail))
            raw.write(encode(record))
            raw.flush()
            row = collect(job, record)
            counts[row["collection_status"]] += 1
            rows.write(encode(row))
    names = (*FILES[:3], "raw.jsonl", "details.jsonl")
    save(folder / "collection.json", dict(kind=kind, counts=dict(counts),
         ended_utc=datetime.now(timezone.utc).isoformat(), sha256={k: sha(folder / k) for k in names}))
    verify(folder, before_packaging=True)
    package = folder / f"{kind}-tv5.zip"
    with zipfile.ZipFile(package, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            z.write(folder / name, name)
    package.with_suffix(".zip.sha256").write_text(f"{sha(package)}  {package.name}\n", encoding="ascii")
    return verify(folder)


def smoke(folder):
    questions = [dict(question_id=f"SYN{i:02}", question=f"Ví dụ {i}. Doanh thu thuần AAA quý 3/2024?",
                      question_date="2025-02-15") for i in range(36)]
    store, _ = build_synthetic_demo_store()
    cfg = LLMConfig(model="offline-fixture", max_repair_calls=2, max_retries=0)
    def respond(system, prompt, config):
        if config.seed == 33:
            return "invalid"
        return json.dumps(dict(kind="unsupported", category="metric_outside_catalog",
                               tickers=["AAA"], period="2024Q3", reason="Synthetic fixture"))
    hashes = dict(schedule=hashlib.sha256(encode(schedule(questions))).hexdigest(), code=code_hash(),
                  questions=hashlib.sha256(encode(questions)).hexdigest())
    return execute(folder, questions, store, cfg, MockLLMClient(responder=respond), "synthetic", hashes)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("smoke", "verify", "draft", "live"))
    parser.add_argument("folder", type=Path)
    for name in ("questions", "facts", "config", "lock", "b0-zip"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--lock-sha256")
    args = parser.parse_args()
    if not args.folder.resolve().is_relative_to((ROOT / "runs").resolve()):
        parser.error("Use a private folder under runs/")
    if args.action == "verify":
        return verify(args.folder)
    if args.action == "smoke":
        return smoke(args.folder)
    if not all((args.questions, args.facts, args.config, args.b0_zip)):
        parser.error("Require --questions --facts --config --b0-zip")
    inputs = (args.questions, args.facts, args.config, args.b0_zip)
    hashes = manifest(*inputs)
    if args.action == "draft":
        args.folder.mkdir(parents=True, exist_ok=False)
        save(args.folder / "scorer-files.json", scorer_files())
        save(args.folder / "lock.draft.json", dict(stage="draft", hashes=hashes, gold_sha256=None,
             scorer_sha256=scorer_hash(), decision_sha256=None, tv5_reviewed=False, dev_passed=False,
             snapshot_confirmed=False))
        return hashes
    if not args.lock or not args.lock_sha256 or sha(args.lock) != args.lock_sha256:
        parser.error("Supply approved lock and its independently confirmed digest")
    check_lock(read(args.lock), hashes)
    import pandas as pd
    cfg = load_llm_config(args.config)
    if cfg.base_url.rstrip("/").removesuffix("/v1") not in ("http://127.0.0.1:11434", "http://localhost:11434"):
        raise ValueError("Use local Ollama for the private questions")
    if cfg.provider != "ollama" or cfg.max_retries != 0 or cfg.max_repair_calls != 2:
        raise ValueError("Expected approved Ollama configuration, 0 retries, 2 repairs")
    store = build_fact_store(pd.read_csv(args.facts), load_vn30_reference(ROOT / DEFAULT_VN30_PATH))
    questions = read(args.questions)
    b0_rows = b0_frozen.run_frozen(questions, args.facts, zip_path=args.b0_zip, companies=ROOT / DEFAULT_VN30_PATH)
    if hashes != manifest(*inputs):
        raise ValueError("Inputs changed while loading")
    return execute(args.folder, questions, store, cfg, create_llm_client(cfg), "live", hashes, args.lock_sha256,
                   b0_rows=b0_rows)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
