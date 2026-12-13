"""Tổng hợp lỗi thực thi của một session GĐ3 mà KHÔNG lộ nội dung Test.

Đầu ra chỉ gồm số đếm, loại lỗi đã che giá trị, phân bố token/latency và mức trùng lỗi giữa các
phương pháp. Không in câu hỏi, ``raw_response``, ``output``, giá trị số hay Gold. Mã câu hỏi chỉ in khi
truyền ``--show-ids`` (mặc định tắt).

Dùng (người giữ session chạy trên máy riêng, gửi lại JSON đầu ra)::

    python scripts/diagnose_phase3_errors.py --session-dir runs/phase3/<session> \
        [--config configs/llm.phase3.ollama.json] [--out diag.json] [--show-ids]

Đọc ``collected.jsonl`` (hoặc ``raw.jsonl``) và, nếu có, ``detail_logs/{A,B,C}.jsonl``.

Câu hỏi mà bản tổng hợp trả lời:

- lỗi nằm ở lớp nào: ``error_type`` theo phương pháp × chế độ; với C là JSON hỏng hay vi phạm ngôn ngữ
  (``category`` + thông điệp đã che); với B là loại lỗi sandbox;
- có dấu hiệu môi trường không: lượt bị cắt ở ``max_tokens`` (đầu ra dài / lặp khoảng trắng do grammar),
  ``prompt_tokens`` sát ``num_ctx``, latency sát ``timeout_sec``, ``model_version`` lạ;
- lỗi có gắn với câu (dữ liệu/câu hỏi) không: số câu lỗi k/6 job, giao lỗi giữa A/B/C và trạng thái B0
  của các câu đó (B0 chạy cùng Semantic Layer + Snapshot, không qua LLM).
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

LLM_METHODS = ("A", "B", "C", "B1", "D")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_MASKS = (
    (re.compile(r"'[^'\n]*'"), "'…'"),
    (re.compile(r'"[^"\n]*"'), '"…"'),
    (re.compile(r"\[[^\[\]\n]*\]"), "[…]"),
    (re.compile(r"\d+(?:[.,]\d+)*"), "N"),
)


def mask(message: str | None, limit: int = 140) -> str:
    """Che mọi giá trị trích dẫn / số / danh sách trong thông điệp lỗi, chỉ giữ khuôn."""
    text = (message or "").strip().splitlines()[0] if (message or "").strip() else ""
    for pat, rep in _MASKS:
        text = pat.sub(rep, text)
    return text[:limit]


def attempts_of(raw: str) -> list[str]:
    """``raw_response`` của log chi tiết: 1 lượt = chuỗi; nhiều lượt = JSON list các chuỗi."""
    if not raw:
        return [""]
    if raw.startswith("["):
        try:
            data = json.loads(raw)
            if isinstance(data, list) and all(isinstance(x, str) for x in data):
                return data
        except ValueError:
            pass
    return [raw]


def shape_of(text: str) -> str:
    """Hình dạng một lượt trả lời (không nhìn nội dung): rỗng / chủ yếu khoảng trắng / JSON chưa đóng / JSON."""
    if not text.strip():
        return "empty"
    ws = sum(ch.isspace() for ch in text) / len(text)
    if len(text) > 400 and ws > 0.5:
        return "whitespace_runaway"
    try:
        json.loads(text)
        return "valid_json"
    except ValueError:
        pass
    if text.count("{") > text.count("}") or text.count("[") > text.count("]"):
        return "unclosed_json"
    return "invalid_json_other"


def _stats(values: Iterable[float]) -> dict[str, float] | None:
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return None
    vals.sort()
    p95 = vals[min(len(vals) - 1, int(round(0.95 * (len(vals) - 1))))]
    return {"n": len(vals), "min": vals[0], "median": statistics.median(vals), "p95": p95, "max": vals[-1]}


def summarise(session: Path, *, max_tokens: int, num_ctx: int, timeout_ms: float,
              show_ids: bool = False) -> dict[str, Any]:
    records = _read_jsonl(session / "collected.jsonl") or _read_jsonl(session / "raw.jsonl")
    if not records:
        raise SystemExit(f"Không thấy collected.jsonl / raw.jsonl trong {session}")

    out: dict[str, Any] = {"session": session.name, "n_records": len(records),
                           "limits": {"max_tokens": max_tokens, "num_ctx": num_ctx, "timeout_ms": timeout_ms}}

    # 1) Theo phương pháp × chế độ
    by_mm: dict[str, Counter] = defaultdict(Counter)
    coll_status: Counter = Counter()
    collect_errors: Counter = Counter()
    fails: dict[str, Counter] = defaultdict(Counter)   # method -> qid -> số job lỗi
    totals: dict[str, Counter] = defaultdict(Counter)  # method -> qid -> số job
    b0_status: dict[str, str] = {}
    meta_by_method: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    calls_hist: dict[str, Counter] = defaultdict(Counter)
    for r in records:
        m, mode, qid = str(r.get("method")), str(r.get("mode")), str(r.get("question_id"))
        et = r.get("error_type")
        by_mm[f"{m}.{mode}"]["jobs"] += 1
        by_mm[f"{m}.{mode}"][f"error:{et}" if et else "no_error"] += 1
        coll_status[str(r.get("collection_status", "n/a"))] += 1
        for e in r.get("errors") or []:
            collect_errors[str(e)] += 1
        totals[m][qid] += 1
        if et:
            fails[m][qid] += 1
        if m == "B0":
            status = ((r.get("output") or {}).get("status")) or "n/a"
            b0_status[qid] = str(status)
        meta = r.get("execution_meta") or {}
        for k in ("prompt_tokens", "completion_tokens", "latency_ms"):
            if meta.get(k) is not None:
                meta_by_method[m][k].append(meta[k])
        calls_hist[f"{m}.{mode}"][int(meta.get("num_llm_calls", -1))] += 1
    out["by_method_mode"] = {k: dict(v) for k, v in sorted(by_mm.items())}
    out["collection_status"] = dict(coll_status)
    out["collect_errors"] = dict(collect_errors)
    out["num_llm_calls_hist"] = {k: dict(sorted(v.items())) for k, v in sorted(calls_hist.items())}
    out["execution_meta_stats"] = {m: {k: _stats(v) for k, v in d.items()} for m, d in sorted(meta_by_method.items())}

    # 2) Lỗi gắn với câu?
    per_q: dict[str, Any] = {}
    failing_sets: dict[str, set[str]] = {}
    for m in sorted(totals):
        if m == "B0":
            continue
        hist = Counter(f"{fails[m].get(q, 0)}/{n}" for q, n in totals[m].items())
        always = {q for q, n in totals[m].items() if fails[m].get(q, 0) == n}
        some = {q for q in totals[m] if fails[m].get(q, 0) > 0}
        failing_sets[m] = some
        per_q[m] = {
            "questions": len(totals[m]),
            "fail_hist": dict(sorted(hist.items())),
            "questions_always_fail": len(always),
            "questions_any_fail": len(some),
            "b0_status_of_any_fail": dict(Counter(b0_status.get(q, "n/a") for q in some)),
        }
        if show_ids:
            per_q[m]["ids_always_fail"] = sorted(always)
            per_q[m]["ids_any_fail"] = sorted(some)
    main = [m for m in ("A", "B", "C") if m in failing_sets]
    overlap: dict[str, int] = {}
    for i, a in enumerate(main):
        for b in main[i + 1:]:
            overlap[f"{a}&{b}"] = len(failing_sets[a] & failing_sets[b])
    if len(main) == 3:
        inter = failing_sets["A"] & failing_sets["B"] & failing_sets["C"]
        overlap["A&B&C"] = len(inter)
        overlap["A&B&C_b0_status"] = dict(Counter(b0_status.get(q, "n/a") for q in inter))  # type: ignore[assignment]
        if show_ids:
            overlap["A&B&C_ids"] = sorted(inter)  # type: ignore[assignment]
    out["per_question"] = per_q
    out["failing_question_overlap"] = overlap
    out["b0_status_all"] = dict(Counter(b0_status.values()))

    # 3) Log chi tiết từng phương pháp LLM
    details: dict[str, Any] = {}
    for m in LLM_METHODS:
        rows = _read_jsonl(session / "detail_logs" / f"{m}.jsonl")
        if not rows:
            continue
        d: dict[str, Any] = {"rows": len(rows)}
        d["model_version"] = dict(Counter(str(r.get("model_version")) for r in rows))
        d["parse_status"] = dict(Counter(str(r.get("parse_status")) for r in rows))
        d["sandbox_status"] = dict(Counter(str(r.get("sandbox_status")) for r in rows))
        d["output_status"] = dict(Counter(str(r.get("output_status")) for r in rows))
        err_rows = [r for r in rows if r.get("error_type")]
        d["error_type"] = dict(Counter(str(r.get("error_type")) for r in err_rows))
        d["error_message_masked"] = dict(Counter(f"{r.get('error_type')} | {mask(r.get('error_message'))}"
                                                 for r in err_rows).most_common(30))
        shapes_all: Counter = Counter()
        shapes_err: Counter = Counter()
        attempt_lens: list[int] = []
        truncated_jobs = 0
        ctx_risky = 0
        near_timeout = 0
        for r in rows:
            atts = attempts_of(str(r.get("raw_response") or ""))
            for a in atts:
                shapes_all[shape_of(a)] += 1
                attempt_lens.append(len(a))
            if r.get("error_type"):
                for a in atts:
                    shapes_err[shape_of(a)] += 1
            calls = max(1, int(r.get("num_llm_calls") or 1))
            if int(r.get("completion_tokens") or 0) >= 0.98 * max_tokens * calls:
                truncated_jobs += 1
            if int(r.get("prompt_tokens") or 0) / calls + max_tokens > num_ctx:
                ctx_risky += 1
            if float(r.get("latency_ms") or 0) / calls >= 0.9 * timeout_ms:
                near_timeout += 1
        d["attempt_shape_all"] = dict(shapes_all)
        d["attempt_shape_in_error_jobs"] = dict(shapes_err)
        d["attempt_chars"] = _stats(attempt_lens)
        d["jobs_all_calls_hit_max_tokens"] = truncated_jobs
        d["jobs_prompt_plus_max_tokens_over_num_ctx"] = ctx_risky
        d["jobs_latency_per_call_ge_90pct_timeout"] = near_timeout
        if m == "C":
            d["c_error_category"] = dict(Counter(
                (re.match(r"^\[([a-z_]+)\]", str(r.get("error_message") or "")) or [None, "none"])[1]
                for r in err_rows if r.get("error_type") == "c_language_error"))
        details[m] = d
    out["detail_logs"] = details
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--session-dir", required=True)
    ap.add_argument("--config", default="configs/llm.phase3.ollama.json")
    ap.add_argument("--out", help="ghi JSON ra file thay vì in ra màn hình")
    ap.add_argument("--show-ids", action="store_true", help="in kèm mã câu hỏi (mặc định tắt)")
    args = ap.parse_args(argv)
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8")) if Path(args.config).is_file() else {}
    summary = summarise(Path(args.session_dir), max_tokens=int(cfg.get("max_tokens", 1024)),
                        num_ctx=int(cfg.get("context_window_tokens", 8192)),
                        timeout_ms=float(cfg.get("timeout_sec", 180.0)) * 1000.0, show_ids=args.show_ids)
    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
