"""Dịch vụ nghiệp vụ cho Demo truy vết M5 (GĐ4) — không đụng mã nguồn đóng băng GĐ3."""

from __future__ import annotations

import hashlib
import json
from csv import DictReader
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import pandas as pd

from ..b0.output import answer_contract
from ..b0.system import DISCLAIMER, B0System
from ..etl.pilot_snapshot import load_reference_tables
from ..etl.semantic_adapter import (
    TV1_TO_TV2_ITEM_CODE,
    build_fact_store,
)
from ..method_c.pipeline import MethodC, run_offline as run_c1_offline
from ..pipelines.config import LLMConfig, load_llm_config
from ..pipelines.contract import PipelineOutput
from ..pipelines.llm_client import create_llm_client
from ..semantic.catalog import ITEMS
from ..semantic.periods import Period
from ..semantic.store import FactStore
from .pipeline import MethodC22, run_c22_offline


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_source_report_lookup(facts_df: pd.DataFrame) -> dict[tuple[Any, ...], str]:
    """Ánh xạ ``(ticker, source_ref)`` & khóa logic -> ``source_report_id`` mà không sửa ``FactStore``."""
    lookup: dict[tuple[Any, ...], str] = {}
    if facts_df.empty or "source_report_id" not in facts_df.columns:
        return lookup
    has_ref = "source_ref" in facts_df.columns
    for row in facts_df.itertuples(index=False):
        srid = getattr(row, "source_report_id", None)
        if not isinstance(srid, str) or not srid.strip():
            continue
        ticker = str(getattr(row, "ticker", "")).upper().strip()
        srid_clean = srid.strip()
        if has_ref:
            sref = str(getattr(row, "source_ref", "")).strip()
            if sref:
                lookup[("ref", ticker, sref)] = srid_clean
        raw_item = str(getattr(row, "item_code", "")).strip()
        item_tv2 = TV1_TO_TV2_ITEM_CODE.get(raw_item, raw_item)
        fy = getattr(row, "fiscal_year", 0)
        fq = getattr(row, "fiscal_quarter", 0)
        pt = str(getattr(row, "period_type", "Q")).strip()
        if pd.notna(fy) and pd.notna(fq):
            lookup[("item", ticker, item_tv2, int(fy), int(fq), pt)] = srid_clean
    return lookup


def load_demo_store(facts_path: Path | None) -> tuple[FactStore, dict[tuple[Any, ...], str], dict[str, Any]]:
    """Nạp ``FactStore`` từ Snapshot CSV nếu có, nếu không dùng dữ liệu giả lập demo."""
    if facts_path is None or not facts_path.is_file():
        store, lookup = build_synthetic_demo_store()
        return store, lookup, {"mode": "synthetic_fallback", "facts_path": None, "facts_sha256": None}

    _, _, vn30 = load_reference_tables()
    raw_df = pd.read_csv(facts_path)
    lookup = build_source_report_lookup(raw_df)
    store = build_fact_store(raw_df, vn30)
    return store, lookup, {
        "mode": "snapshot_csv",
        "facts_path": str(facts_path),
        "facts_sha256": compute_file_sha256(facts_path),
        "rows": len(raw_df),
        "tickers": len(store.tickers()),
    }


def _syn_row(
    ticker: str,
    period: str,
    item_code: str,
    value_vnd: float,
    *,
    as_of_date: str,
    report_version: int = 1,
    source_report_id: str,
    source_ref: str,
    period_type: str = "Q",
    is_restated: bool = False,
) -> dict[str, Any]:
    p = Period.parse(period)
    return {
        "ticker": ticker,
        "fiscal_year": p.year,
        "fiscal_quarter": p.quarter,
        "period_type": period_type,
        "item_code": item_code,
        "item_type": ITEMS[item_code].item_type,
        "value": value_vnd,
        "unit": ITEMS[item_code].unit,
        "scope": "consolidated",
        "as_of_date": as_of_date,
        "report_version": report_version,
        "source_ref": source_ref,
        "source_report_id": source_report_id,
        "is_restated": is_restated,
        "derived_from": "",
    }


def build_synthetic_demo_store() -> tuple[FactStore, dict[tuple[Any, ...], str]]:
    """Kho giả lập gọn phục vụ Demo M5 (``AAA``, ``SYN_BANK``, ``SYN_E`` — không dùng dữ liệu Test)."""
    companies = pd.DataFrame(
        [
            {"ticker": "AAA", "group": "non_financial"},
            {"ticker": "SYN_BANK", "group": "bank"},
            {"ticker": "SYN_E", "group": "non_financial"},
        ]
    )
    rows = [
        _syn_row("AAA", "2023Q3", "IS.NET_REVENUE", 1200e9, as_of_date="2023-10-28",
                 source_report_id="AAA_2023Q3_CONSOL_ORIG", source_ref="vci:AAA:2023Q3:IS:isa1"),
        _syn_row("AAA", "2023Q3", "IS.GROSS_PROFIT", 360e9, as_of_date="2023-10-28",
                 source_report_id="AAA_2023Q3_CONSOL_ORIG", source_ref="vci:AAA:2023Q3:IS:isa3"),
        _syn_row("AAA", "2024Q3", "IS.NET_REVENUE", 1500e9, as_of_date="2024-10-28",
                 source_report_id="AAA_2024Q3_CONSOL_ORIG", source_ref="vci:AAA:2024Q3:IS:isa1"),
        _syn_row("AAA", "2024Q3", "IS.GROSS_PROFIT", 450e9, as_of_date="2024-10-28",
                 source_report_id="AAA_2024Q3_CONSOL_ORIG", source_ref="vci:AAA:2024Q3:IS:isa3"),
        _syn_row("AAA", "2024Q3", "IS.NPAT", 160e9, as_of_date="2024-10-28",
                 source_report_id="AAA_2024Q3_CONSOL_ORIG", source_ref="vci:AAA:2024Q3:IS:isa19"),
        _syn_row("SYN_BANK", "2024Q4", "IS.BANK_NII", 30e9, as_of_date="2025-01-25",
                 period_type="YTD", source_report_id="SYNBANK_FY2024_ORIG", source_ref="syn:BANK:FY2024:nii"),
        _syn_row("SYN_BANK", "2024Q4", "IS.BANK_TOI", 40e9, as_of_date="2025-01-25",
                 period_type="YTD", source_report_id="SYNBANK_FY2024_ORIG", source_ref="syn:BANK:FY2024:toi"),
        _syn_row("SYN_E", "2024Q4", "BS.EQUITY_PARENT", 100e9, as_of_date="2025-01-25",
                 source_report_id="SYNE_2024Q4_ORIG", source_ref="syn:SYNE:2024Q4:eq"),
    ]
    df = pd.DataFrame(rows)
    lookup = build_source_report_lookup(df)
    store = FactStore(df.drop(columns=["source_report_id"]), companies)
    return store, lookup


@dataclass(frozen=True)
class DemoPreset:
    preset_id: str
    title: str
    category: str
    question: str
    question_date: str
    method: str
    needs_snapshot: bool
    offline_json: dict[str, Any] | None = None


DEMO_PRESETS: dict[str, DemoPreset] = {
    "ok_multistep_aaa": DemoPreset(
        preset_id="ok_multistep_aaa",
        title="1. Ca đúng nhiều bước (AAA — giả lập)",
        category="Đúng (ok, nhiều bước C2.2)",
        question="Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?",
        question_date="2025-02-15",
        method="C2.2 (Offline JSON)",
        needs_snapshot=False,
        offline_json={
            "decomposition": {
                "intent": "derived_metric",
                "tickers": ["AAA"],
                "periods": ["2024Q3"],
                "ownership_scope": "not_applicable",
                "expected_unit": "ratio",
                "sub_questions": [
                    "Tra doanh thu thuần AAA quý 3/2024",
                    "Tra lợi nhuận gộp AAA quý 3/2024",
                    "Tính giá vốn = doanh thu thuần − lợi nhuận gộp",
                    "Chia lợi nhuận gộp cho giá vốn",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "tickers": ["AAA"], "period": "2024Q3", "unit": "VND"},
                    {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3", "unit": "VND"},
                    {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "VND"},
                    {"step_id": "Q4", "op": "divide", "operands": ["Q2", "Q3"], "depends_on": ["Q2", "Q3"], "unit": "ratio"},
                ],
                "output_step": "Q4",
                "output_ticker": "AAA",
                "output_period": "2024Q3",
                "output_metric": "formula",
                "output_unit": "ratio",
            },
        },
    ),
    "ok_real_fpt_roe": DemoPreset(
        preset_id="ok_real_fpt_roe",
        title="2. Ca đúng Snapshot thật (FPT ROE FY2024 — B0 / C2.2)",
        category="Đúng (ok, dữ liệu thật VN30)",
        question="ROE cổ đông mẹ FPT năm 2024 bằng bao nhiêu? Dùng LNST mẹ cả năm và bình quân vốn mẹ đầu/cuối năm.",
        question_date="2026-11-29",
        method="C2.2 (Offline JSON)",
        needs_snapshot=True,
        offline_json={
            "decomposition": {
                "intent": "lookup",
                "tickers": ["FPT"],
                "periods": ["FY2024"],
                "ownership_scope": "parent",
                "expected_unit": "ratio",
                "sub_questions": ["Tra ROE cổ đông mẹ 4 quý/năm tài chính 2024 của FPT"],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {"step_id": "Q1", "op": "lookup", "metric": "roe_ttm", "tickers": ["FPT"], "period": "FY2024", "unit": "ratio"}
                ],
                "output_step": "Q1",
                "output_ticker": "FPT",
                "output_period": "TTM@2024-12-31",
                "output_metric": "roe_ttm",
                "output_unit": "ratio",
            },
        },
    ),
    "clarify_bank_revenue": DemoPreset(
        preset_id="clarify_bank_revenue",
        title="3. Ca hỏi lại (Ngân hàng hỏi doanh thu thuần)",
        category="Hỏi lại (needs_clarification)",
        question="Doanh thu thuần năm 2024 của SYN_BANK là bao nhiêu?",
        question_date="2025-03-01",
        method="C2.2 (Offline JSON)",
        needs_snapshot=False,
        offline_json={
            "decomposition": {
                "intent": "clarify",
                "tickers": ["SYN_BANK"],
                "periods": ["FY2024"],
                "ownership_scope": "not_applicable",
                "expected_unit": "VND",
                "sub_questions": ["Ngân hàng không có doanh thu thuần; cần chọn NII hoặc TOI"],
                "ambiguity_reason": "SYN_BANK là ngân hàng, không báo cáo doanh thu thuần.",
                "clarify_candidates": ["net_interest_income", "total_operating_income"],
            },
            "plan": {
                "kind": "clarify",
                "metric": "net_revenue",
                "tickers": ["SYN_BANK"],
                "period": "FY2024",
                "candidates": ["bank_nii", "bank_toi"],
                "reason": "SYN_BANK là ngân hàng nên không có 'doanh thu thuần'. Bạn muốn xem Thu nhập lãi thuần (NII) hay Tổng thu nhập hoạt động (TOI)?",
            },
        },
    ),
    "missing_data_unpublished": DemoPreset(
        preset_id="missing_data_unpublished",
        title="4. Ca thiếu dữ liệu (Kỳ chưa công bố tại as_of_date)",
        category="Thiếu dữ liệu (missing_data)",
        question="Tính chênh lệch lợi nhuận gộp quý 3/2024 so với quý 3/2023 của AAA.",
        question_date="2023-11-15",
        method="C2.2 (Offline JSON)",
        needs_snapshot=False,
        offline_json={
            "decomposition": {
                "intent": "compare_change",
                "tickers": ["AAA"],
                "periods": ["2024Q3", "2023Q3"],
                "ownership_scope": "not_applicable",
                "expected_unit": "VND",
                "sub_questions": [
                    "Tra lợi nhuận gộp AAA 2024Q3 tại ngày 2023-11-15",
                    "Tra lợi nhuận gộp AAA 2023Q3 tại ngày 2023-11-15",
                    "Lấy Q1 trừ Q2",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {"step_id": "Q1", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2024Q3", "unit": "VND"},
                    {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "tickers": ["AAA"], "period": "2023Q3", "unit": "VND"},
                    {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "VND"},
                ],
                "output_step": "Q3",
                "output_ticker": "AAA",
                "output_period": "2024Q3",
                "output_metric": "formula",
                "output_unit": "VND",
            },
        },
    ),
}


def format_step_rows(out: PipelineOutput) -> list[dict[str, Any]]:
    trace = out.details.get("c22_trace") or {}
    return list(trace.get("steps") or [])


def format_input_rows(
    out: PipelineOutput,
    source_report_lookup: dict[tuple[Any, ...], str] | None = None,
) -> list[dict[str, Any]]:
    lookup = source_report_lookup or {}
    rows: list[dict[str, Any]] = []
    for ref in out.inputs:
        srid = getattr(ref, "source_report_id", None) or lookup.get(("ref", ref.ticker.upper(), ref.source_ref))
        rows.append(
            {
                "item_code": ref.item_code,
                "ticker": ref.ticker,
                "period": ref.period,
                "value": ref.value,
                "unit": ref.unit,
                "report_version": ref.report_version,
                "as_of_date": ref.as_of_date,
                "is_restated": ref.is_restated,
                "source_report_id": srid or "(chưa gắn mã báo cáo)",
                "source_ref": ref.source_ref,
                "derived_from": ref.derived_from or "",
            }
        )
    return rows


_LOCATOR_FIELDS = (
    "source_report_id", "source_ref", "ticker", "observed_value", "unit", "pdf_page", "printed_page",
    "line_code", "line_label", "line_locator_status", "verification_status", "source_url",
)


def load_source_locators(path: Path) -> dict[tuple[str, str, str, Decimal, str], dict[str, str]]:
    """Load locators by report, cell reference, ticker, observed value and unit."""
    locators = {}
    ambiguous = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = DictReader(stream)
        required = set(_LOCATOR_FIELDS[:5])
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"CSV truy vết thiếu cột: {', '.join(sorted(required - set(reader.fieldnames or ())))}")
        for entry in reader:
            values = {field: (entry.get(field) or "").strip() for field in _LOCATOR_FIELDS}
            try:
                observed = Decimal(values["observed_value"])
            except InvalidOperation:
                continue
            report, ref, ticker, unit = (values[k] for k in ("source_report_id", "source_ref", "ticker", "unit"))
            if not all((report, ref, ticker, unit)) or not observed.is_finite():
                continue
            key = (report, ref, ticker.upper(), observed, unit)
            details = {field: values[field] for field in _LOCATOR_FIELDS[5:]}
            if key in locators and locators[key] != details:
                ambiguous.add(key)
            locators[key] = details
    return {key: value for key, value in locators.items() if key not in ambiguous}


def attach_source_locators(
    rows: list[dict[str, Any]], locators: dict[tuple[str, str, str, Decimal, str], dict[str, str]],
) -> list[dict[str, Any]]:
    """Keep unverified and unmatched inputs visible without guessing a PDF location."""
    enriched = []
    for row in rows:
        key = (row["source_report_id"], row["source_ref"], row["ticker"].upper(), Decimal(str(row["value"])), row["unit"])
        match = locators.get(key, {})
        status = match.get("verification_status") or ""
        fields = {field: match.get(field, "") for field in _LOCATOR_FIELDS[5:-1]}
        if status in ("source_unverified", "version_mismatch"):
            fields = {field: "" for field in fields} | {"verification_status": status}
        pdf_url = ""
        if match and status not in ("source_unverified", "version_mismatch"):
            try:
                parts = urlsplit(match["source_url"])
                page = int(fields["pdf_page"]) if fields["pdf_page"].isascii() and fields["pdf_page"].isdigit() else 0
                if parts.scheme in ("https", "http") and parts.hostname and not parts.username and not parts.password:
                    pdf_url = urlunsplit(parts._replace(fragment=f"page={page}" if page > 0 else parts.fragment))
            except ValueError:
                pass
        enriched.append({**row, **fields, "pdf_url": pdf_url})
    return enriched


def run_custom_question(
    question: str,
    *,
    question_id: str = "DEMO_Q",
    question_date: str | None = None,
    method: str = "B0",
    store: FactStore,
    source_report_lookup: dict[tuple[Any, ...], str] | None = None,
    llm_config: LLMConfig | None = None,
    offline_plan_json: str | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Thực thi một câu hỏi qua ``B0``, ``C1``, ``C2.2 (Offline JSON)`` hoặc ``C2.2 (LLM)``."""
    out: PipelineOutput
    error_message: str | None = None

    if method == "B0":
        sys_b0 = B0System(store, policy="default")
        out = answer_contract(sys_b0, question, question_id=question_id, question_date=question_date)
    elif method == "C2.2 (Offline JSON)":
        if offline_plan_json is None:
            raise ValueError("C2.2 (Offline JSON) cần JSON kế hoạch đầu vào.")
        obj = json.loads(offline_plan_json) if isinstance(offline_plan_json, str) else offline_plan_json
        out = run_c22_offline(
            store, obj, question=question, question_id=question_id, question_date=question_date, verify=True
        )
    elif method in ("C1 (LLM)", "C2.1 (LLM)", "C2.2 (LLM)"):
        if llm_config is None:
            raise ValueError("Thiếu LLMConfig cho chế độ gọi LLM.")
        client = create_llm_client(llm_config)
        if method == "C1 (LLM)":
            pipe: Any = MethodC(llm_config, client, store)
        elif method == "C2.1 (LLM)":
            from ..method_c.v21 import VERSION as V21_VERSION

            pipe = MethodC(llm_config, client, store, language_version=V21_VERSION)
            pipe.pipeline_name = "C2.1"
        else:
            pipe = MethodC22(llm_config, client, store)
        res = pipe.run_question(
            question_id=question_id,
            question_text=question,
            question_date=question_date,
        )
        if res.output is None:
            error_message = "; ".join(res.validation_errors) or res.log_record.error_message
            return {
                "output": None,
                "error_message": error_message,
                "log_record": res.log_record.to_dict(),
                "step_rows": [],
                "input_rows": [],
                "disclaimer": DISCLAIMER,
            }
        out = res.output
        return {
            "output": out,
            "output_dict": out.to_dict(),
            "error_message": error_message,
            "log_record": res.log_record.to_dict(),
            "step_rows": format_step_rows(out),
            "input_rows": format_input_rows(out, source_report_lookup),
            "disclaimer": DISCLAIMER,
        }
    else:
        raise ValueError(f"Chưa hỗ trợ phương pháp: {method!r}")

    return {
        "output": out,
        "output_dict": out.to_dict(),
        "error_message": error_message,
        "step_rows": format_step_rows(out),
        "input_rows": format_input_rows(out, source_report_lookup),
        "disclaimer": DISCLAIMER,
    }


def run_preset(
    preset_id: str,
    *,
    snapshot_store: FactStore | None = None,
    snapshot_lookup: dict[tuple[Any, ...], str] | None = None,
) -> dict[str, Any]:
    """Chạy một ca mẫu dựng sẵn (dùng Snapshot thật nếu có, tự fallback sang kho giả lập nếu chưa có CSV)."""
    preset = DEMO_PRESETS[preset_id]
    if preset.needs_snapshot and snapshot_store is not None:
        store, lookup, mode_used = snapshot_store, snapshot_lookup or {}, "snapshot_csv"
    else:
        store, lookup = build_synthetic_demo_store()
        mode_used = "synthetic_fallback" if preset.needs_snapshot else "synthetic"
        if preset.needs_snapshot and snapshot_store is None:
            # Dùng ca AAA fallback nếu không có file Snapshot v1.0 cục bộ.
            alt = DEMO_PRESETS["ok_multistep_aaa"]
            res = run_custom_question(
                alt.question,
                question_id=preset_id,
                question_date=alt.question_date,
                method="C2.2 (Offline JSON)",
                store=store,
                source_report_lookup=lookup,
                offline_plan_json=alt.offline_json,
            )
            res["mode_used"] = "synthetic_fallback"
            res["preset"] = alt
            return res

    res = run_custom_question(
        preset.question,
        question_id=preset.preset_id,
        question_date=preset.question_date,
        method=preset.method,
        store=store,
        source_report_lookup=lookup,
        offline_plan_json=preset.offline_json,
    )
    res["mode_used"] = mode_used
    res["preset"] = preset
    return res
