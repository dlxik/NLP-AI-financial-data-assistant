"""scripts/diagnose_phase3_errors.py: tổng hợp lỗi session GĐ3 không được lộ câu hỏi / đầu ra / giá trị."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("diag", ROOT / "scripts/diagnose_phase3_errors.py")
diag = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(diag)

SECRET = "BIMAT_XYZ"


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def test_summary_counts_errors_without_leaking_content(tmp_path: Path) -> None:
    meta = {"latency_ms": 10.0, "num_llm_calls": 1, "prompt_tokens": 4000, "completion_tokens": 1024,
            "total_tokens": 5024}
    recs = [
        {"job_id": "B0.first_pass.1.Q1", "method": "B0", "mode": "first_pass", "run": 1, "seed": 11,
         "question_id": "Q1", "raw_response": SECRET, "output": {"status": "ok", "value": 123456789},
         "error_type": None, "execution_meta": {**meta, "num_llm_calls": 0}},
    ]
    for run in (1, 2, 3):
        recs.append({"job_id": f"C.first_pass.{run}.Q1", "method": "C", "mode": "first_pass", "run": run,
                     "seed": 11, "question_id": "Q1", "raw_response": SECRET, "output": None,
                     "error_type": "c_language_error", "execution_meta": meta})
    _write(tmp_path / "collected.jsonl", recs)
    _write(tmp_path / "detail_logs" / "C.jsonl", [
        {"question_id": "Q1", "model_version": "qwen2.5:3b", "parse_status": "ok", "num_llm_calls": 1,
         "prompt_tokens": 4000, "completion_tokens": 1024, "latency_ms": 10.0,
         "error_type": "c_language_error",
         "error_message": f"[metric_outside_catalog] chỉ số không có trong danh mục: '{SECRET}' 2024",
         "raw_response": json.dumps({"kind": "query", "metric": SECRET})},
        {"question_id": "Q1", "model_version": "qwen2.5:3b", "parse_status": "parse_error", "num_llm_calls": 1,
         "prompt_tokens": 4000, "completion_tokens": 1024, "latency_ms": 10.0, "error_type": "json_parse_error",
         "error_message": "JSON không đọc được", "raw_response": '{"kind": "query",' + "\n" * 1000},
    ])
    out = diag.summarise(tmp_path, max_tokens=1024, num_ctx=8192, timeout_ms=180000.0)
    text = json.dumps(out, ensure_ascii=False)
    assert SECRET not in text and "123456789" not in text and "Q1" not in text
    assert out["by_method_mode"]["C.first_pass"] == {"jobs": 3, "error:c_language_error": 3}
    assert out["per_question"]["C"]["fail_hist"] == {"3/3": 1}
    assert out["per_question"]["C"]["b0_status_of_any_fail"] == {"ok": 1}
    c = out["detail_logs"]["C"]
    assert c["c_error_category"] == {"metric_outside_catalog": 1}
    assert c["jobs_all_calls_hit_max_tokens"] == 2
    assert c["attempt_shape_in_error_jobs"]["whitespace_runaway"] == 1
    assert "Q1" in json.dumps(diag.summarise(tmp_path, max_tokens=1024, num_ctx=8192, timeout_ms=1.0,
                                             show_ids=True))
