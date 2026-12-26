"""Chạy đối chứng GĐ4 (``B0``, ``C1``, ``C2.2``, tùy chọn ``C2.1``) trên Dev phân tầng & ca giả lập."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from fin_assistant.b0.output import answer_contract  # noqa: E402
from fin_assistant.b0.system import B0System  # noqa: E402
from fin_assistant.c22.demo_service import build_synthetic_demo_store  # noqa: E402
from fin_assistant.c22.pipeline import MethodC22  # noqa: E402
from fin_assistant.etl.pilot_snapshot import load_reference_tables  # noqa: E402
from fin_assistant.etl.semantic_adapter import build_fact_store  # noqa: E402
from fin_assistant.evaluation import CaseScore, GoldCase, score_case  # noqa: E402
from fin_assistant.method_c.pipeline import MethodC  # noqa: E402
from fin_assistant.pipelines.adapters import dev_case_to_gold_dict  # noqa: E402
from fin_assistant.pipelines.config import LLMConfig, load_llm_config  # noqa: E402
from fin_assistant.pipelines.llm_client import LLMClient, create_llm_client  # noqa: E402
from fin_assistant.pipelines.logging import RunLogger  # noqa: E402

SYNTHETIC_P4_CASES: list[dict[str, Any]] = [
    {
        "question_id": "SYN_P4_01",
        "family": "synthetic_multistep_ratio",
        "question": "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?",
        "question_date": "2025-02-15",
        "gold": {
            "question_id": "SYN_P4_01",
            "status": "ok",
            "answer_type": "single",
            "metric": "__non_empty__",
            "ticker": "AAA",
            "period": "2024Q3",
            "value": 450.0 / 1050.0,
            "unit": "ratio",
            "abs_tol": 1e-4,
            "rel_tol": 1e-4,
            "family": "synthetic_multistep_ratio",
        },
    },
    {
        "question_id": "SYN_P4_02",
        "family": "synthetic_multistep_sub",
        "question": "Doanh thu thuần trừ lợi nhuận gộp rồi trừ lợi nhuận sau thuế toàn tập đoàn của AAA quý 3/2024 bằng bao nhiêu?",
        "question_date": "2025-02-15",
        "gold": {
            "question_id": "SYN_P4_02",
            "status": "ok",
            "answer_type": "single",
            "metric": "__non_empty__",
            "ticker": "AAA",
            "period": "2024Q3",
            "value": 890e9,
            "unit": "VND",
            "abs_tol": 1.0,
            "rel_tol": 1e-6,
            "family": "synthetic_multistep_sub",
        },
    },
    {
        "question_id": "SYN_P4_03",
        "family": "synthetic_avg_periods",
        "question": "Trung bình cộng lợi nhuận gộp quý 3/2024 và quý 3/2023 của AAA bằng bao nhiêu?",
        "question_date": "2025-02-15",
        "gold": {
            "question_id": "SYN_P4_03",
            "status": "ok",
            "answer_type": "single",
            "metric": "__non_empty__",
            "ticker": "AAA",
            "period": "2024Q3",
            "value": 405e9,
            "unit": "VND",
            "abs_tol": 1.0,
            "rel_tol": 1e-6,
            "family": "synthetic_avg_periods",
        },
    },
    {
        "question_id": "SYN_P4_04",
        "family": "synthetic_missing_unpublished",
        "question": "Tính chênh lệch lợi nhuận gộp quý 3/2024 so với quý 3/2023 của AAA.",
        "question_date": "2023-11-15",
        "gold": {
            "question_id": "SYN_P4_04",
            "status": "missing_data",
            "answer_type": "action",
            "metric": "__non_empty__",
            "ticker": "AAA",
            "period": "2024Q3",
            "family": "synthetic_missing_unpublished",
        },
    },
    {
        "question_id": "SYN_P4_05",
        "family": "synthetic_bank_clarify",
        "question": "Doanh thu thuần năm 2024 của SYN_BANK là bao nhiêu?",
        "question_date": "2025-03-01",
        "gold": {
            "question_id": "SYN_P4_05",
            "status": "needs_clarification",
            "answer_type": "action",
            "metric": "net_revenue",
            "ticker": "SYN_BANK",
            "period": "FY2024",
            "required_candidates": ["net_interest_income", "total_operating_income"],
            "family": "synthetic_bank_clarify",
        },
    },
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_ollama_endpoint(base_url: str, *, timeout_sec: float = 3.0) -> None:
    """Kiểm tra nhanh Ollama đang chạy trước khi đánh giá LLM."""
    base = base_url.rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    url = base + "/api/tags"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            if resp.status >= 400:
                raise RuntimeError(f"Ollama trả mã lỗi HTTP {resp.status} tại {url}")
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Không kết nối được tới Ollama tại {url}: {exc}") from exc


def select_stratified_cases(cases: list[dict[str, Any]], sample_size: int | None) -> list[dict[str, Any]]:
    """Lấy mẫu phân tầng round-robin ổn định theo ``family_id`` trên tập Dev."""
    if sample_size is None or sample_size >= len(cases):
        return list(cases)
    if sample_size <= 0:
        return []
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in cases:
        buckets[str(item.get("family_id", "unknown"))].append(item)
    ordered_families = sorted(buckets.keys())
    selected: list[dict[str, Any]] = []
    idx = 0
    while len(selected) < sample_size:
        progressed = False
        for fam in ordered_families:
            if idx < len(buckets[fam]) and len(selected) < sample_size:
                selected.append(buckets[fam][idx])
                progressed = True
        if not progressed:
            break
        idx += 1
    return selected


def score_phase4_case(gold: GoldCase, prediction: dict[str, Any] | None) -> CaseScore:
    """Chấm một ca thử nghiệm GĐ4 theo quy ước v1.2 (giữ nguyên ``scorer.score_case``)."""
    if prediction is None or prediction.get("error_type"):
        return score_case(gold, None)

    pred = dict(prediction)
    if gold.metric == "__non_empty__":
        raw_m = pred.get("metric")
        if isinstance(raw_m, str) and raw_m.strip() and raw_m != "unresolved":
            pred["metric"] = "__non_empty__"
        else:
            pred["metric"] = ""
    if gold.status in ("missing_data", "not_meaningful") and pred.get("answer_type") == "table":
        if pred.get("value") is None:
            pred["answer_type"] = "action"
    if {"roe_ttm", "roe_total"}.issubset(gold.required_candidates):
        cands = {str(c) for c in (pred.get("candidates") or [])}
        if "roe_basis" in cands:
            cands.update({"roe_ttm", "roe_total"})
            pred["candidates"] = sorted(cands)
    return score_case(gold, pred)


def _aggregate_run_metrics(
    *,
    method: str,
    mode: str,
    seed: int | None,
    gold_cases: list[GoldCase],
    predictions: list[dict[str, Any] | None],
    traces: list[dict[str, Any]],
    cfg: LLMConfig,
) -> dict[str, Any]:
    scores = [score_phase4_case(g, p) for g, p in zip(gold_cases, predictions)]
    n = len(scores)
    a = sum(s.answered for s in scores)
    w = sum(s.wrong_answer for s in scores)
    beh_ok = sum(s.behavior_correct for s in scores)
    silent_wrong = sum(s.silent_wrong for s in scores)
    unnec_clarify = sum(s.unnecessary_clarification for s in scores)

    numeric_indices = [i for i, g in enumerate(gold_cases) if g.status == "ok"]
    numeric_total = len(numeric_indices)
    numeric_correct = sum(1 for i in numeric_indices if scores[i].behavior_correct)

    clarify_indices = [i for i, g in enumerate(gold_cases) if g.status == "needs_clarification"]
    clarify_total = len(clarify_indices)
    clarify_correct = sum(1 for i in clarify_indices if scores[i].behavior_correct)

    refused_unsupported = sum(
        1
        for p in predictions
        if isinstance(p, dict)
        and str((p.get("details") or {}).get("c_outcome", "")).startswith("unsupported:")
    )
    execution_error = sum(1 for t in traces if t.get("error_type") is not None)
    first_err_steps = Counter(
        str(t["first_error_step"]) for t in traces if t.get("first_error_step") is not None
    )
    attempt_stages = Counter(
        str(att.get("stage", "unknown"))
        for t in traces
        for att in (t.get("attempts") or [])
    )

    total_calls = sum(int(t.get("num_llm_calls", 0)) for t in traces)
    total_prompt = sum(int(t.get("prompt_tokens", 0)) for t in traces)
    total_comp = sum(int(t.get("completion_tokens", 0)) for t in traces)
    total_lat = round(sum(float(t.get("latency_ms", 0.0)) for t in traces), 2)
    avg_lat = round(total_lat / n, 2) if n else 0.0
    est_cost = cfg.estimate_cost_usd(total_prompt, total_comp)

    return {
        "method": method,
        "mode": mode,
        "seed": seed,
        "N": n,
        "A": a,
        "W": w,
        "correct_answers": a - w,
        "behavior_correct_count": beh_ok,
        "behavior_accuracy": round(beh_ok / n, 4) if n else None,
        "numeric_total": numeric_total,
        "numeric_correct": numeric_correct,
        "clarify_total": clarify_total,
        "clarify_correct": clarify_correct,
        "unnecessary_clarification": unnec_clarify,
        "silent_wrong_count": silent_wrong,
        "refused_unsupported": refused_unsupported,
        "execution_error": execution_error,
        "first_error_step_counts": dict(first_err_steps),
        "attempt_stage_counts": dict(attempt_stages),
        "total_llm_calls": total_calls,
        "total_prompt_tokens": total_prompt,
        "total_completion_tokens": total_comp,
        "total_latency_ms": total_lat,
        "avg_latency_ms": avg_lat,
        "projected_216_runs_minutes": round(avg_lat * 216.0 / 60000.0, 2) if n else None,
        "estimated_cost_usd": est_cost,
        "cases": [
            {
                "question_id": g.question_id,
                "family": g.family,
                "expected_status": g.status,
                "predicted_status": s.predicted_status,
                "behavior_correct": s.behavior_correct,
                "silent_wrong": s.silent_wrong,
                "errors": list(s.errors),
                "first_error_step": t.get("first_error_step"),
                "error_type": t.get("error_type"),
                "num_llm_calls": t.get("num_llm_calls", 0),
                "latency_ms": t.get("latency_ms", 0.0),
            }
            for g, s, t in zip(gold_cases, scores, traces)
        ],
    }


def _render_markdown_summary(summary: dict[str, Any]) -> str:
    lines = [
        "# Kết quả đối chứng GĐ4",
        "",
        f"- **Nguồn Dev 38:** `{summary.get('dev38_source') or 'không dùng'}`",
        f"- **Model:** `{summary['model']}` (`{summary['model_version']}`)",
        f"- **Số câu:** `{summary['question_count']}` (thật: `{summary['real_question_count']}`, giả lập: `{summary['synthetic_question_count']}`)",
        f"- **Tổng thời gian chạy:** `{summary['elapsed_sec']} s`",
        "",
        "| Phương pháp | Chế độ | Seed | N | Đúng hành vi | Đúng số (ok) | Sai âm thầm | Từ chối | Lỗi thực thi | Lượt gọi LLM | TB ms/câu | Ước tính 216 lượt (phút) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary["runs"]:
        lines.append(
            f"| {r['method']} | {r['mode']} | {r['seed'] if r['seed'] is not None else '-'} | {r['N']} | "
            f"{r['behavior_correct_count']}/{r['N']} | {r['numeric_correct']}/{r['numeric_total']} | "
            f"{r['silent_wrong_count']} | {r['refused_unsupported']} | {r['execution_error']} | "
            f"{r['total_llm_calls']} | {r['avg_latency_ms']} | {r['projected_216_runs_minutes']} |"
        )
    if summary.get("skipped_methods"):
        lines.extend(["", "## Phương pháp bỏ qua", ""])
        for m, reason in summary["skipped_methods"].items():
            lines.append(f"- **{m}:** {reason}")
    lines.append("")
    return "\n".join(lines)


def run_eval(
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
    client_override: LLMClient | None = None,
    dev_zip_path: Path | None = None,
    dev38_source: str = "snapshot",
) -> dict[str, Any]:
    if dev38_source not in ("snapshot", "legacy", "pdf-candidate"):
        raise ValueError("Unknown Dev38 source")
    if dev38_source != "snapshot" and (dev_zip_path is not None or synthetic_only):
        raise ValueError("Fixed Dev38 source cannot be combined with Dev ZIP or synthetic-only")
    if out_dir.exists() and any(out_dir.iterdir()) and not overwrite:
        raise FileExistsError(f"Thư mục kết quả đã có dữ liệu: {out_dir}. Dùng --overwrite nếu muốn ghi đè.")
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = load_llm_config(config_path)
    if timeout_override is not None:
        from dataclasses import replace

        cfg = replace(cfg, timeout_sec=float(timeout_override))

    need_llm = any(m != "B0" for m in methods)
    if client_override is not None:
        client: LLMClient | None = client_override
    elif need_llm:
        if cfg.provider.strip().lower() == "ollama":
            probe_ollama_endpoint(cfg.base_url)
        client = create_llm_client(cfg)
    else:
        client = None

    has_v21 = importlib.util.find_spec("fin_assistant.method_c.v21") is not None
    skipped_methods: dict[str, str] = {}
    active_methods: list[str] = []
    for m in methods:
        if m == "C2.1" and not has_v21:
            skipped_methods["C2.1"] = "Không tìm thấy module fin_assistant.method_c.v21 trên nhánh hiện tại (chỉ có trên nhánh test)."
            continue
        active_methods.append(m)

    work_items: list[dict[str, Any]] = []
    real_store = None
    real_count = 0
    dev_zip_manifest: dict[str, Any] | None = None
    dev38_meta = None
    if not synthetic_only:
        if dev38_source != "snapshot":
            if __package__:
                from .tv4_dev38 import fixed_dev38
            else:
                from tv4_dev38 import fixed_dev38
            real_store, all_real, dev38_meta = fixed_dev38(dev38_source == "pdf-candidate")
            facts_path = wide_path = None
        else:
            if facts_path is None or not facts_path.is_file():
                raise FileNotFoundError(f"Không thấy Snapshot CSV: {facts_path}")
            _, _, vn30 = load_reference_tables()
            facts_df = pd.read_csv(facts_path)
            real_store = build_fact_store(facts_df, vn30)
        if dev_zip_path is not None:
            if not dev_zip_path.is_file():
                raise FileNotFoundError(f"Không thấy Dev ZIP: {dev_zip_path}")
            with zipfile.ZipFile(dev_zip_path, "r") as zf:
                dev_zip_manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                q_list = json.loads(zf.read("questions.for-runner.json").decode("utf-8"))
                g_map = {
                    item["question_id"]: item
                    for item in json.loads(zf.read("gold.json").decode("utf-8"))
                }
            combined: list[dict[str, Any]] = []
            for q_item in q_list:
                qid = q_item["question_id"]
                g_raw = dict(g_map[qid])
                if g_raw.get("metric") is None:
                    g_raw["metric"] = "__non_empty__"
                combined.append(
                    {
                        "question_id": qid,
                        "family_id": g_raw.get("family", "unknown"),
                        "question": q_item["question"],
                        "question_date": q_item.get("question_date"),
                        "gold_dict": g_raw,
                    }
                )
            chosen_zip = select_stratified_cases(combined, sample_size)
            real_count = len(chosen_zip)
            for item in chosen_zip:
                work_items.append(
                    {
                        "question_id": item["question_id"],
                        "question": item["question"],
                        "question_date": item["question_date"],
                        "gold": GoldCase.from_dict(item["gold_dict"]),
                        "store": real_store,
                    }
                )
        else:
            if dev38_source == "snapshot":
                all_real = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_text(encoding="utf-8"))
            chosen_real = select_stratified_cases(all_real, sample_size)
            real_count = len(chosen_real)
            for item in chosen_real:
                work_items.append(
                    {
                        "question_id": item["id"],
                        "question": item["question"],
                        "question_date": item.get("question_date"),
                        "gold": GoldCase.from_dict(dev_case_to_gold_dict(item)),
                        "store": real_store,
                    }
                )

    syn_count = 0
    if synthetic_only or include_synthetic:
        syn_store, _ = build_synthetic_demo_store()
        syn_count = len(SYNTHETIC_P4_CASES)
        for sc in SYNTHETIC_P4_CASES:
            work_items.append(
                {
                    "question_id": sc["question_id"],
                    "question": sc["question"],
                    "question_date": sc["question_date"],
                    "gold": GoldCase.from_dict(sc["gold"]),
                    "store": syn_store,
                }
            )

    gold_cases = [w["gold"] for w in work_items]
    t_start = time.perf_counter()
    runs_summary: list[dict[str, Any]] = []

    for method in active_methods:
        mode_seed_list: list[tuple[str, int | None]] = (
            [("first_pass", None)]
            if method == "B0"
            else [(mode, seed) for mode in modes for seed in seeds]
        )
        for mode, seed in mode_seed_list:
            tag = f"{method.lower().replace('.', '_')}_{mode}" + (f"_s{seed}" if seed is not None else "")
            logger = RunLogger(out_dir / f"llm_logs_{tag}.jsonl")
            preds: list[dict[str, Any] | None] = []
            traces: list[dict[str, Any]] = []
            repair_budget = max(0, repair_max_calls - 1) if mode == "repair" else 0

            for item in work_items:
                store = item["store"]
                qid = item["question_id"]
                qtext = item["question"]
                qdate = item["question_date"]

                if method == "B0":
                    t0 = time.perf_counter()
                    b0 = B0System(store, policy="default")
                    out = answer_contract(b0, qtext, question_id=qid, question_date=qdate)
                    lat = round((time.perf_counter() - t0) * 1000.0, 2)
                    pred = out.to_dict()
                    preds.append(pred)
                    traces.append(
                        {
                            "question_id": qid,
                            "method": method,
                            "mode": mode,
                            "seed": seed,
                            "error_type": None,
                            "first_error_step": None,
                            "attempts": [],
                            "num_llm_calls": 0,
                            "prompt_tokens": 0,
                            "completion_tokens": 0,
                            "latency_ms": lat,
                        }
                    )
                    continue

                assert client is not None
                if method == "C1":
                    pipe: Any = MethodC(cfg, client, store, logger=logger)
                elif method == "C2.2":
                    pipe = MethodC22(cfg, client, store, logger=logger)
                elif method == "C2.1":
                    from fin_assistant.method_c.v21 import VERSION as V21_VERSION

                    pipe = MethodC(cfg, client, store, logger=logger, language_version=V21_VERSION)
                    pipe.pipeline_name = "C2.1"
                else:
                    raise ValueError(f"Phương pháp không hỗ trợ trong script GĐ4: {method!r}")

                res = pipe.run_question(
                    question_id=qid,
                    question_text=qtext,
                    question_date=qdate,
                    run_id=f"{tag}_{qid}",
                    seed_override=seed,
                    max_repair_calls_override=repair_budget,
                )
                rec = res.log_record
                if method == "C2.1" and rec.pipeline_name != "C2.1":
                    from dataclasses import replace as dc_replace

                    rec = dc_replace(rec, pipeline_name="C2.1")
                    res = dc_replace(res, log_record=rec)
                pred_dict = res.to_scorer_record()
                preds.append(pred_dict)

                details = (res.output.details if res.output is not None else {}) or {}
                c22_trace = details.get("c22_trace") or {}
                saved_attempts = details.get("c_attempts") if res.output is not None else list(res.attempts)
                traces.append(
                    {
                        "question_id": qid,
                        "method": method,
                        "mode": mode,
                        "seed": seed,
                        "output_status": rec.output_status,
                        "error_type": rec.error_type,
                        "error_message": rec.error_message,
                        "first_error_step": c22_trace.get("first_error_step"),
                        "steps": c22_trace.get("steps", []),
                        "decomposition": c22_trace.get("decomposition"),
                        "attempts": saved_attempts or [],
                        "soft_warnings_accepted": details.get("soft_warnings_accepted", []),
                        "c_outcome": details.get("c_outcome"),
                        "num_llm_calls": rec.num_llm_calls,
                        "prompt_tokens": rec.prompt_tokens,
                        "completion_tokens": rec.completion_tokens,
                        "latency_ms": rec.latency_ms,
                    }
                )

            (out_dir / f"predictions_{tag}.jsonl").write_text(
                "\n".join(json.dumps(p, ensure_ascii=False) for p in preds) + "\n", encoding="utf-8"
            )
            (out_dir / f"per_step_traces_{tag}.jsonl").write_text(
                "\n".join(json.dumps(t, ensure_ascii=False) for t in traces) + "\n", encoding="utf-8"
            )
            runs_summary.append(
                _aggregate_run_metrics(
                    method=method,
                    mode=mode,
                    seed=seed,
                    gold_cases=gold_cases,
                    predictions=preds,
                    traces=traces,
                    cfg=cfg,
                )
            )

    facts_sha = _sha256_file(facts_path) if (not synthetic_only and facts_path and facts_path.is_file()) else None
    dev_zip_sha = _sha256_file(dev_zip_path) if (not synthetic_only and dev_zip_path and dev_zip_path.is_file()) else None
    summary: dict[str, Any] = {
        "dev38_source": None if synthetic_only or dev_zip_path else dev38_source,
        "dev38_manifest": dev38_meta,
        "model": cfg.model,
        "model_version": cfg.api_version,
        "provider": cfg.provider,
        "config_path": str(config_path),
        "input_sha256": {
            "config": _sha256_file(config_path),
            "facts": facts_sha,
            "wide_csv": _sha256_file(wide_path) if (not synthetic_only and wide_path and wide_path.is_file()) else None,
            "dev_zip": dev_zip_sha,
            "snapshot_matches_dev_zip": (
                (facts_sha == dev_zip_manifest.get("snapshot_sha256"))
                if (dev_zip_manifest is not None and facts_sha is not None)
                else None
            ),
        },
        "question_count": len(work_items),
        "real_question_count": real_count,
        "synthetic_question_count": syn_count,
        "elapsed_sec": round(time.perf_counter() - t_start, 2),
        "skipped_methods": skipped_methods,
        "runs": runs_summary,
    }
    (out_dir / "eval_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "eval_summary.md").write_text(_render_markdown_summary(summary), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Đánh giá đối chứng GĐ4 (B0, C1, C2.2) trên Dev & giả lập.")
    parser.add_argument("--facts", default="data/snapshots/v1.0/fact_financials_vn30_v1.0.csv")
    parser.add_argument("--wide-csv", default="data/snapshots/v1.0/fact_financials_wide_v1.0.csv")
    parser.add_argument("--dev-zip", default=None)
    parser.add_argument("--dev38-source", choices=("snapshot", "legacy", "pdf-candidate"), default="snapshot")
    parser.add_argument("--config", default="configs/llm.phase3.ollama.json")
    parser.add_argument("--methods", default="B0,C1,C2.2")
    parser.add_argument("--modes", default="first_pass,repair")
    parser.add_argument("--seeds", default="11")
    parser.add_argument("--repair-max-calls", type=int, default=3)
    parser.add_argument("--sample-size", type=int, default=None)
    parser.add_argument("--include-synthetic", action="store_true")
    parser.add_argument("--synthetic-only", action="store_true")
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    methods = tuple(m.strip().upper() for m in args.methods.split(",") if m.strip())
    modes = tuple(m.strip() for m in args.modes.split(",") if m.strip())
    seeds = tuple(int(s.strip()) for s in args.seeds.split(",") if s.strip())

    summary = run_eval(
        facts_path=Path(args.facts) if args.facts else None,
        wide_path=Path(args.wide_csv) if args.wide_csv else None,
        config_path=Path(args.config),
        methods=methods,
        modes=modes,
        seeds=seeds,
        repair_max_calls=args.repair_max_calls,
        sample_size=args.sample_size,
        include_synthetic=args.include_synthetic,
        synthetic_only=args.synthetic_only,
        out_dir=Path(args.out_dir),
        timeout_override=args.timeout,
        overwrite=args.overwrite,
        dev_zip_path=Path(args.dev_zip) if args.dev_zip else None,
        dev38_source=args.dev38_source,
    )
    print((Path(args.out_dir) / "eval_summary.md").read_text(encoding="utf-8"))
    return 0 if summary["question_count"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
