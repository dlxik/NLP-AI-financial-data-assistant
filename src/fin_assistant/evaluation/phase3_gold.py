"""Convert a keeper's sealed Gold to scorer format without guessing metric policy."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from .models import GoldCase


def convert_keeper_gold(
    questions: Sequence[Mapping[str, Any]],
    sealed_gold: Sequence[Mapping[str, Any]],
    metric_by_family: Mapping[str, str],
    *,
    overrides: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Join by ID, preserve original values, and require a reviewed metric map.

    The mapping is part of the frozen output contract, not inferred from Test
    wording or model predictions. Overrides may supply expected ticker/period,
    warning codes and candidates, but may not replace sealed value/status.
    """
    question_by_id = {q.get("id"): q for q in questions}
    gold_by_id = {g.get("question_id"): g for g in sealed_gold}
    if (not questions or len(question_by_id) != len(questions) or
            len(gold_by_id) != len(sealed_gold) or set(question_by_id) != set(gold_by_id)):
        raise ValueError("keeper questions and sealed Gold must have identical unique IDs")
    overrides = overrides or {}
    if set(overrides) - set(question_by_id):
        raise ValueError("override references unknown question")
    converted: list[dict[str, Any]] = []
    for question in questions:
        qid = question["id"]
        source = gold_by_id[qid]
        family = question.get("family_id")
        metric = metric_by_family.get(family)
        if not isinstance(metric, str) or not metric.strip():
            raise ValueError(f"missing reviewed metric for family: {family}")
        tickers = question.get("tickers")
        if not isinstance(tickers, list) or len(tickers) != 1:
            raise ValueError(f"ticker needs explicit review: {qid}")
        status = source["status"]
        if status == "ok":
            answer_type = "single"
        elif status == "empty_valid":
            answer_type = "table"
        else:
            answer_type = "action"
        row = {
            "question_id": qid,
            "status": status,
            "answer_type": answer_type,
            "metric": metric,
            "ticker": tickers[0],
            "period": question.get("period"),
            "value": source.get("value"),
            "unit": source.get("unit"),
            "abs_tol": source.get("abs_tol", 1e-6),
            "rel_tol": source.get("rel_tol", 1e-6),
            "family": family,
            "required_candidates": source.get("candidates", []),
            "required_warning_codes": [],
        }
        supplement = overrides.get(qid, {})
        forbidden = {"question_id", "status", "value", "unit", "abs_tol", "rel_tol", "family"}
        if set(supplement) & forbidden:
            raise ValueError(f"override attempts to change sealed Gold: {qid}")
        row.update(supplement)
        GoldCase.from_dict(row)  # Fail closed on bad scorer schema.
        converted.append(row)
    return converted
