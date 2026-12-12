"""Chạy B0 trên 30 câu pilot công khai, dùng snapshot TV1 qua Semantic Layer, xuất Output Contract.

Chỉ dùng cho tập ``pilot_public``. Không đọc Gold để trả lời: Gold chỉ được bộ chấm TV5 đọc sau
khi đã có dự đoán (xem ``scripts/run_b0_pilot.py``).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable
from hashlib import sha256

import pandas as pd

from ..etl.pilot_snapshot import DEFAULT_FIXTURE_ID, ROOT, build_pilot_store
from ..pipelines.contract import PipelineOutput, validate_output_contract
from ..semantic.store import FactStore
from .output import answer_contract
from .system import B0System

DEFAULT_QUESTIONS = ROOT / "benchmark/phase1/pilot_questions.json"


def load_questions(path: Path | str = DEFAULT_QUESTIONS) -> list[dict[str, Any]]:
    questions = json.loads(Path(path).read_text(encoding="utf-8"))
    sealed = [q["id"] for q in questions if q.get("split") not in (None, "pilot_public", "dev")]
    if sealed:
        raise ValueError(f"B0 pilot runner chỉ chạy tập công khai; gặp câu không công khai: {sealed}")
    return questions


def run_pilot(
    questions: Iterable[dict[str, Any]],
    *,
    policy: str = "default",
    facts_path: Path | None = None,
) -> list[tuple[PipelineOutput, list[str]]]:
    """Trả ``(PipelineOutput, lỗi contract)`` cho từng câu; store dựng theo fixture của câu."""
    stores: dict[str, FactStore] = {}
    systems: dict[str, B0System] = {}
    outputs = []
    facts = None
    if facts_path is not None:
        with facts_path.open("rb") as stream:
            digest = sha256(stream.read()).hexdigest()
            stream.seek(0)
            facts = pd.read_csv(stream)
    for q in questions:
        fixture = q.get("fixture_id") or q.get("snapshot_id") or DEFAULT_FIXTURE_ID
        if fixture not in systems:
            stores[fixture] = build_pilot_store(fixture, snapshot_facts=facts)
            # Pilot GĐ1 đóng băng theo quy ước ROE 30/11/2026: hỏi lại ROE với chủ đề roe_total (P22).
            systems[fixture] = B0System(stores[fixture], policy=policy, roe_clarification_metric="roe_total")
        out = answer_contract(systems[fixture], q["question"], question_id=q["id"],
                              question_date=q.get("question_date"))
        out.details["fixture_id"] = fixture
        if facts is not None:
            out.details["snapshot_sha256"] = digest
        outputs.append((out, validate_output_contract(out)))
    return outputs
