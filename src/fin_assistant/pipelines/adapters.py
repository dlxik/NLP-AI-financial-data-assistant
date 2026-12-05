"""Adapter chuyển đổi giữa TV2 (B0/Semantic), TV4 (Gold) và Output Contract v0.1 (TV3/TV5)."""

from __future__ import annotations

import calendar
import re
from typing import Any

from fin_assistant.pipelines.contract import (
    AnswerType,
    InputRef,
    InterpretedQuery,
    MetricRow,
    PipelineOutput,
    Status,
    WarnCode,
    WarningItem,
)


TV2_TO_EVAL_CANDIDATES: dict[str, str] = {
    "bank_nii": "net_interest_income",
    "bank_toi": "total_operating_income",
    "bank_interest_income": "interest_income",
}

TV4_TO_CONTRACT_WARN_CODES: dict[str, str] = {
    "BANK_REVENUE_UNDEFINED": WarnCode.BANK_NO_NET_REVENUE.value,
    "MISSING_OPENING_EQUITY": WarnCode.MISSING_INPUT.value,
}

_Q_SLASH_RE = re.compile(r"^Q(?P<q>[1-4])/(?P<year>\d{4})$", re.IGNORECASE)
_Q_ISO_RE = re.compile(r"^(?P<year>\d{4})Q(?P<q>[1-4])$", re.IGNORECASE)
_TTM_METRICS = frozenset({"roe_total", "roe_ttm", "roa_total", "roa_ttm"})


def normalize_tv4_warn_code(code: str) -> str:
    """Ánh xạ mã cảnh báo từ schema nguồn TV4 sang ``WarnCode`` chuẩn hóa."""
    if code in TV4_TO_CONTRACT_WARN_CODES:
        return TV4_TO_CONTRACT_WARN_CODES[code]
    return WarnCode(code).value


def normalize_tv4_unit(value: float | None, unit: str | None) -> tuple[float | None, str | None]:
    """Quy đổi đơn vị tỷ lệ ``pct`` (0..100) của Gold nguồn TV4 sang ``ratio`` (0..1)."""
    if unit == "pct":
        return (value / 100.0 if value is not None else None), "ratio"
    return value, unit


def _to_iso_quarter(period: str | None) -> str | None:
    if period is None:
        return None
    text = period.strip()
    m = _Q_SLASH_RE.match(text)
    if m:
        return f"{m.group('year')}Q{m.group('q')}"
    return text


def normalize_period_label(
    period: str | None,
    *,
    metric: str | None = None,
    transform: str | None = None,
) -> str | None:
    """Chuẩn hóa nhãn kỳ TV2 (vd ``Q4/2024``) sang nhãn chuẩn Output Contract / Gold."""
    iso_p = _to_iso_quarter(period)
    if iso_p is None:
        return None
    m = _Q_ISO_RE.match(iso_p)
    if not m:
        return iso_p
    year = int(m.group("year"))
    quarter = int(m.group("q"))

    is_ytd = (
        (transform is not None and transform.startswith("ytd"))
        or (metric is not None and ("_ytd" in metric))
    )
    if is_ytd:
        if quarter == 4:
            return f"FY{year}"
        return f"{quarter * 3}M{year}"

    if metric in _TTM_METRICS and (transform is None or transform == "ttm"):
        month = quarter * 3
        day = calendar.monthrange(year, month)[1]
        return f"TTM@{year:04d}-{month:02d}-{day:02d}"

    return iso_p


def normalize_metric_for_eval(metric_id: str, transform: str | None = None) -> str:
    """Chuẩn hóa tên metric từ TV2 khi kỳ đã mang nghĩa ``FY`` hoặc ``9M``."""
    if metric_id == "net_revenue_ytd":
        return "net_revenue"
    if metric_id == "net_revenue_ytd_yoy":
        return "net_revenue_yoy"
    if transform == "ytd" and metric_id.endswith("_ytd"):
        return metric_id[:-4]
    if transform == "ytd_yoy" and metric_id.endswith("_ytd_yoy"):
        return metric_id[:-8] + "_yoy"
    return metric_id


def _map_candidates(candidates: Any, *, normalize_for_eval: bool) -> tuple[str, ...]:
    items = [str(c) for c in (candidates or ())]
    if not normalize_for_eval:
        return tuple(items)
    return tuple(TV2_TO_EVAL_CANDIDATES.get(item, item) for item in items)


def _convert_inputs(raw_inputs: Any) -> tuple[InputRef, ...]:
    converted: list[InputRef] = []
    for item in raw_inputs or ():
        d = item if isinstance(item, dict) else item.to_dict()
        converted.append(
            InputRef(
                item_code=str(d["item_code"]),
                ticker=str(d["ticker"]),
                period=_to_iso_quarter(str(d["period"])) or str(d["period"]),
                value=float(d["value"]),
                unit=str(d["unit"]),
                source_ref=str(d["source_ref"]),
                report_version=int(d.get("report_version", 1)),
                as_of_date=str(d.get("as_of_date", "")),
                is_restated=bool(d.get("is_restated", False)),
                derived_from=d.get("derived_from"),
            )
        )
    return tuple(converted)


def _convert_warnings(
    raw_warnings: Any,
    *,
    result_period: str | None = None,
    metric: str | None = None,
    transform: str | None = None,
    normalize_for_eval: bool = False,
) -> tuple[WarningItem, ...]:
    converted: list[WarningItem] = []
    for item in raw_warnings or ():
        d = item if isinstance(item, dict) else item.to_dict()
        raw_wp = d.get("period")
        if normalize_for_eval and raw_wp is not None and raw_wp == result_period:
            norm_wp = normalize_period_label(raw_wp, metric=metric, transform=transform)
        else:
            norm_wp = _to_iso_quarter(raw_wp)
        # A missing balance-sheet input denotes a stock at quarter-end, not a
        # quarterly flow. Gold locates P28 at 2023-12-31, not 2023Q4.
        if (
            normalize_for_eval
            and str(d.get("code")) == "missing_input"
            and str(d.get("item_code") or "").startswith("BS.")
            and norm_wp is not None
        ):
            quarter = _Q_ISO_RE.match(norm_wp)
            if quarter:
                year, q = int(quarter.group("year")), int(quarter.group("q"))
                month = q * 3
                day = calendar.monthrange(year, month)[1]
                norm_wp = f"{year:04d}-{month:02d}-{day:02d}"
        converted.append(
            WarningItem(
                code=WarnCode(d["code"]),
                message=str(d["message"]),
                ticker=d.get("ticker"),
                period=norm_wp,
                item_code=d.get("item_code"),
                severity=str(d.get("severity", "warning")),
            )
        )
    return tuple(converted)


def _convert_row(
    raw_row: Any,
    *,
    transform: str | None,
    normalize_for_eval: bool,
) -> MetricRow:
    d = raw_row if isinstance(raw_row, dict) else raw_row.to_dict()
    raw_metric = str(d["metric"])
    metric = normalize_metric_for_eval(raw_metric, transform) if normalize_for_eval else raw_metric
    period = (
        normalize_period_label(d.get("period"), metric=raw_metric, transform=transform)
        if normalize_for_eval
        else _to_iso_quarter(d.get("period"))
    )
    return MetricRow(
        metric=metric,
        ticker=str(d["ticker"]),
        period=period,
        status=Status(d["status"]),
        value=d.get("value"),
        unit=d.get("unit"),
        formula=str(d.get("formula", "")),
        inputs=_convert_inputs(d.get("inputs")),
        warnings=_convert_warnings(
            d.get("warnings"),
            result_period=d.get("period"),
            metric=raw_metric,
            transform=transform,
            normalize_for_eval=normalize_for_eval,
        ),
        candidates=_map_candidates(d.get("candidates"), normalize_for_eval=normalize_for_eval),
        details=dict(d.get("details", {})),
    )


def b0_answer_to_pipeline_output(
    answer: Any,
    *,
    question_id: str,
    unwrap_single_rank: bool = True,
    normalize_for_eval: bool = True,
) -> PipelineOutput:
    """Chuyển ``B0Answer`` (hoặc ``B0Answer.to_dict()``) sang ``PipelineOutput`` chuẩn.

    Args:
        answer: Đối tượng ``B0Answer`` của TV2 hoặc dict tương đương.
        question_id: Mã câu hỏi trong Benchmark/Pilot (vd ``"P01"``).
        unwrap_single_rank: Khi ``op == "rank"`` trả về 1 dòng ``ok`` (P25/P26),
            rút gọn thành ``answer_type="single"`` để khớp Gold nguồn.
        normalize_for_eval: Chuẩn hóa nhãn kỳ (``Q4/2024`` → ``2024Q4`` / ``FY2024`` / ``TTM@...``),
            tên metric ``_ytd`` và token ``candidates`` ngân hàng theo Output Contract.
    """
    d = answer if isinstance(answer, dict) else answer.to_dict()
    pipeline = str(d.get("method", "B0"))
    qdate = d.get("question_date")
    query_d = d.get("query")
    assumptions = tuple(str(a) for a in (d.get("assumptions") or ()))
    transform = query_d.get("transform") if isinstance(query_d, dict) else None

    iq: InterpretedQuery | None = None
    if isinstance(query_d, dict):
        iq = InterpretedQuery(
            ticker=query_d["tickers"][0] if len(query_d.get("tickers") or ()) == 1 else None,
            tickers=tuple(str(t) for t in (query_d.get("tickers") or ())),
            metric=query_d.get("metric"),
            period=_to_iso_quarter(query_d.get("period")),
            transform=transform,
            scope="consolidated",
            assumptions=assumptions,
        )

    res_d = d.get("result")
    if res_d is None:
        status = Status(d["status"])
        raw_metric = str(query_d.get("metric")) if isinstance(query_d, dict) and query_d.get("metric") else "unknown"
        candidates = _map_candidates(d.get("candidates"), normalize_for_eval=normalize_for_eval)
        msg = str(d.get("text") or d.get("reason") or "")
        return PipelineOutput(
            question_id=question_id,
            question_date=qdate,
            pipeline=pipeline,
            status=status,
            answer_type=AnswerType.ACTION,
            metric=raw_metric,
            ticker=iq.ticker if iq else None,
            period=iq.period if iq else None,
            interpreted_query=iq,
            candidates=candidates,
            message=msg,
            details={"b0_reason": d.get("reason")} if d.get("reason") else {},
        )

    # MultiResult có trường "rows"; MetricResult có trường "ticker".
    if "rows" in res_d:
        status = Status(res_d["status"])
        raw_metric = str(res_d["metric"])
        metric = normalize_metric_for_eval(raw_metric, transform) if normalize_for_eval else raw_metric
        rows = tuple(
            _convert_row(r, transform=transform, normalize_for_eval=normalize_for_eval)
            for r in (res_d.get("rows") or ())
        )
        excluded = tuple(
            _convert_row(r, transform=transform, normalize_for_eval=normalize_for_eval)
            for r in (res_d.get("excluded") or ())
        )
        warnings = _convert_warnings(res_d.get("warnings"))

        is_single_rank = (
            unwrap_single_rank
            and isinstance(query_d, dict)
            and query_d.get("op") == "rank"
            and status is Status.OK
            and len(rows) == 1
            and rows[0].status is Status.OK
        )
        if is_single_rank:
            top_row = rows[0]
            return PipelineOutput(
                question_id=question_id,
                question_date=qdate,
                pipeline=pipeline,
                status=Status.OK,
                answer_type=AnswerType.SINGLE,
                metric=top_row.metric,
                ticker=top_row.ticker,
                period=top_row.period,
                value=top_row.value,
                unit=top_row.unit,
                formula=top_row.formula,
                interpreted_query=iq,
                inputs=top_row.inputs,
                warnings=warnings + top_row.warnings,
                candidates=_map_candidates(d.get("candidates"), normalize_for_eval=normalize_for_eval),
                message=str(d.get("text", "")),
                details={"rank_unwrapped_from_table": True, **top_row.details},
            )

        return PipelineOutput(
            question_id=question_id,
            question_date=qdate,
            pipeline=pipeline,
            status=status,
            answer_type=AnswerType.TABLE,
            metric=metric,
            period_policy=res_d.get("period_policy"),
            rows=rows,
            excluded=excluded,
            interpreted_query=iq,
            warnings=warnings,
            candidates=_map_candidates(d.get("candidates"), normalize_for_eval=normalize_for_eval),
            message=str(d.get("text", "")),
        )

    status = Status(res_d["status"])
    raw_metric = str(res_d["metric"])
    metric = normalize_metric_for_eval(raw_metric, transform) if normalize_for_eval else raw_metric
    period = (
        normalize_period_label(res_d.get("period"), metric=raw_metric, transform=transform)
        if normalize_for_eval
        else _to_iso_quarter(res_d.get("period"))
    )
    candidates = _map_candidates(
        res_d.get("candidates") or d.get("candidates"),
        normalize_for_eval=normalize_for_eval,
    )
    return PipelineOutput(
        question_id=question_id,
        question_date=qdate,
        pipeline=pipeline,
        status=status,
        answer_type=AnswerType.SINGLE if status is Status.OK else AnswerType.ACTION,
        metric=metric,
        ticker=res_d.get("ticker"),
        period=period,
        value=res_d.get("value"),
        unit=res_d.get("unit"),
        formula=str(res_d.get("formula", "")),
        interpreted_query=iq,
        inputs=_convert_inputs(res_d.get("inputs")),
        warnings=_convert_warnings(
            res_d.get("warnings"),
            result_period=res_d.get("period"),
            metric=raw_metric,
            transform=transform,
            normalize_for_eval=normalize_for_eval,
        ),
        candidates=candidates,
        message=str(d.get("text", "")),
        details=dict(res_d.get("details", {})),
    )


def dev_case_to_gold_dict(item: dict[str, Any]) -> dict[str, Any]:
    """Chuyển 1 câu từ gói Dev GĐ2 (``benchmark/dev/phase2/*.json``) sang dict ``GoldCase`` của TV5."""
    gold = dict(item["gold"])
    status = str(gold["status"])
    value, unit = normalize_tv4_unit(gold.get("value"), gold.get("unit"))
    if unit == "percentage_point":
        unit = "pp"

    tickers = list(item.get("tickers") or ())
    if not tickers and isinstance(item.get("inputs"), dict) and item["inputs"].get("ticker"):
        tickers = [str(item["inputs"]["ticker"])]
    ticker = tickers[0] if len(tickers) == 1 else None
    period = item.get("period")

    if unit == "ticker":
        # D205/D206 xếp hạng trả mã thắng; dùng answer_type='action'/'single' linh hoạt ở tier rank.
        answer_type = "single"
        ticker = str(value) if value is not None else ticker
        value = None
    elif gold.get("rows") or status == "empty_valid":
        answer_type = "table"
    elif status == "ok":
        answer_type = "single"
    else:
        answer_type = "action"

    req_warn = gold.get("required_warning")
    req_warn_codes = [str(req_warn["code"])] if isinstance(req_warn, dict) and req_warn.get("code") else []
    if isinstance(req_warn, dict) and req_warn.get("ticker"):
        ticker = str(req_warn["ticker"])
    if isinstance(req_warn, dict) and req_warn.get("period"):
        period = str(req_warn["period"])

    return {
        "question_id": str(item["id"]),
        "status": status,
        "answer_type": answer_type,
        "metric": str(item.get("family_id", "unknown")),
        "ticker": ticker,
        "period": period,
        "value": value,
        "unit": unit,
        "rows": list(gold.get("rows") or ()),
        "required_warning_codes": req_warn_codes,
        "required_candidates": list(gold.get("candidates") or ()),
        "abs_tol": float(gold.get("abs_tol", 1e-6 if unit == "ratio" else 1.0)),
        "rel_tol": float(gold.get("rel_tol", 0.0)),
        "row_key_fields": ["ticker", "period"],
        "family": str(item.get("family_id", "")),
    }
