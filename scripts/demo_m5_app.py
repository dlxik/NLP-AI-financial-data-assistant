"""Demo giao diện truy vết nguồn M5 (GĐ4 — TV3): streamlit run scripts/demo_m5_app.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import streamlit as st  # noqa: E402

from fin_assistant.c22.demo_service import (  # noqa: E402
    DEMO_PRESETS,
    attach_source_locators,
    build_synthetic_demo_store,
    compute_file_sha256,
    load_demo_store,
    load_source_locators,
    run_custom_question,
    run_preset,
)
from fin_assistant.pipelines.config import load_llm_config  # noqa: E402

st.set_page_config(page_title="Trợ lý Tài chính VN30 — Demo Truy vết M5", layout="wide")


def _format_value(val: float | None, unit: str | None) -> str:
    if val is None:
        return "Không có giá trị số (hành động / từ chối / thiếu dữ liệu)"
    if unit == "VND":
        return f"{val:,.0f} VND ({val / 1e9:,.2f} tỷ VND)"
    if unit == "ratio":
        return f"{val:.6f} ratio ({val * 100:.2f}%)"
    if unit == "pp":
        return f"{val:.6f} pp ({val * 100:+.2f} điểm %)"
    if unit == "times":
        return f"{val:.4f} lần (times)"
    return f"{val:g} {unit or ''}".strip()


def main() -> None:
    st.title("Trợ lý Dữ liệu Tài chính Tiếng Việt — Demo Truy vết M5")
    st.caption(
        "Đọc kế hoạch, công thức và các ô đầu vào. Liên kết PDF xuất hiện khi có bản ghi đối chiếu nguồn phù hợp."
    )

    with st.sidebar:
        st.header("Cấu hình nguồn & mô hình")
        default_csv = (
            "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv"
            if (ROOT / "data/snapshots/v2.0/fact_financials_vn30_v2.0.csv").is_file()
            else "data/snapshots/v1.0/fact_financials_vn30_v1.0.csv"
        )
        facts_input = st.text_input("Tệp Snapshot CSV", value=default_csv)
        facts_path = (ROOT / facts_input) if not Path(facts_input).is_absolute() else Path(facts_input)

        @st.cache_resource
        def _cached_snapshot(path_str: str, file_revision: tuple[int, int] | None):
            p = Path(path_str)
            return load_demo_store(p if file_revision is not None else None)

        stat = facts_path.stat() if facts_path.is_file() else None
        revision = (stat.st_mtime_ns, stat.st_size) if stat else None
        snap_store, snap_lookup, snap_meta = _cached_snapshot(str(facts_path), revision)
        if snap_meta["mode"] == "snapshot_csv":
            st.success(f"Snapshot thật: {snap_meta['rows']} dòng · {snap_meta['tickers']} mã")
            st.code(f"SHA-256: {snap_meta['facts_sha256'][:16]}...", language="text")
        else:
            st.info("Chưa có CSV cục bộ — đang dùng kho giả lập tích hợp (AAA, SYN_BANK, SYN_E).")

        default_locator = "runs/tv5-audit/locator-reconciliation-20261213/locator-reconciliation-100.csv"
        locator_input = st.text_input("CSV đối chiếu trang và dòng PDF (tùy chọn)",
                                      value=default_locator if (ROOT / default_locator).is_file() else "")
        locators = {}
        locator_sha256 = None
        if locator_input:
            try:
                locator_path = ROOT / locator_input
                locators = load_source_locators(locator_path)
                locator_sha256 = compute_file_sha256(locator_path)
            except (OSError, ValueError) as exc:
                st.warning(f"Không đọc được CSV đối chiếu nguồn: {exc}")

        method = st.selectbox(
            "Phương pháp chạy câu hỏi tùy chỉnh",
            ["B0", "C2.2 (Offline JSON)", "C2.2 (LLM)", "C2.1 (LLM)", "C1 (LLM)"],
            index=0,
        )
        cfg_presets = {
            "Ollama qwen2.5:3b (nhanh)": "configs/llm.phase3.ollama.json",
            "Ollama qwen2.5:7b (mạnh hơn)": "configs/llm.phase4.ollama7b.json",
            "27B API (mẫu)": "configs/llm.phase4.27b.example.json",
            "Tùy chỉnh": "",
        }
        chosen_preset = st.selectbox("Cấu hình mô hình LLM", list(cfg_presets.keys()), index=0)
        cfg_path_str = st.text_input(
            "Đường dẫn cấu hình LLM",
            value=cfg_presets[chosen_preset] or "configs/llm.phase3.ollama.json",
        )
        default_date = st.text_input(
            "Ngày hỏi (as_of_date)",
            value=st.session_state.get("last_date", "2026-12-18"),
        )

    st.subheader("4 Ca mẫu kiểm chứng nhanh (1 chạm — dùng dữ liệu giả lập hoặc Snapshot)")
    cols = st.columns(len(DEMO_PRESETS))
    selected_preset = None
    for idx, (pid, preset) in enumerate(DEMO_PRESETS.items()):
        if cols[idx].button(preset.title, use_container_width=True):
            selected_preset = pid

    if selected_preset:
        st.session_state["last_result"] = run_preset(
            selected_preset,
            snapshot_store=snap_store if snap_meta["mode"] == "snapshot_csv" else None,
            snapshot_lookup=snap_lookup if snap_meta["mode"] == "snapshot_csv" else None,
        )
        p_used = st.session_state["last_result"]["preset"]
        mode = st.session_state["last_result"]["mode_used"]
        st.session_state["last_result"]["reproduction"] = {
            "method": p_used.method, "question": p_used.question, "question_date": p_used.question_date,
            "offline_plan": p_used.offline_json, "source_mode": mode,
            "snapshot_sha256": snap_meta["facts_sha256"] if mode == "snapshot_csv" else None,
        }
        st.session_state["last_question"] = p_used.question
        st.session_state["last_date"] = p_used.question_date
        if p_used.offline_json:
            st.session_state["last_plan_json"] = json.dumps(p_used.offline_json, ensure_ascii=False, indent=2)

    st.divider()
    st.subheader("Hoặc nhập câu hỏi tiếng Việt tùy ý")
    q_text = st.text_area(
        "Câu hỏi",
        value=st.session_state.get(
            "last_question",
            "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?",
        ),
        height=70,
    )
    use_syn = st.checkbox("Chạy trên kho giả lập tích hợp (AAA, SYN_BANK, SYN_E)", value=snap_meta["mode"] != "snapshot_csv")

    offline_json_str = st.session_state.get("last_plan_json", "{}")
    if method == "C2.2 (Offline JSON)":
        offline_json_str = st.text_area("Kế hoạch JSON c-query-2.2", value=offline_json_str, height=180)

    if st.button("Chạy phân tích & truy vết", type="primary"):
        st.session_state.pop("last_result", None)
        if use_syn:
            run_store, run_lookup = build_synthetic_demo_store()
        else:
            run_store, run_lookup = snap_store, snap_lookup
        try:
            cfg_p = ROOT / cfg_path_str if "LLM" in method else None
            llm_cfg = load_llm_config(cfg_p) if cfg_p else None
            result = run_custom_question(
                q_text,
                question_date=default_date,
                method=method,
                store=run_store,
                source_report_lookup=run_lookup,
                llm_config=llm_cfg,
                offline_plan_json=offline_json_str if method == "C2.2 (Offline JSON)" else None,
            )
            mode = "synthetic" if use_syn else snap_meta["mode"]
            result["reproduction"] = {
                "method": method, "question": q_text, "question_date": default_date, "source_mode": mode,
                "snapshot_sha256": snap_meta["facts_sha256"] if mode == "snapshot_csv" else None,
                "llm_config_sha256": compute_file_sha256(cfg_p) if cfg_p else None,
                "offline_plan": json.loads(offline_json_str) if method == "C2.2 (Offline JSON)" else None,
            }
            st.session_state["last_result"] = result
        except Exception as exc:  # noqa: BLE001
            st.error(f"Lỗi thực thi: {exc}")

    res = st.session_state.get("last_result")
    if not res:
        return
    if res.get("error_message"):
        st.error(f"Lỗi: {res['error_message']}")
        if res.get("log_record"):
            with st.expander("Chi tiết log lỗi & lượt gọi LLM"):
                st.json(res["log_record"])
        return

    out = res["output"]
    trace = out.details.get("c22_trace") or {}
    decomp = trace.get("decomposition")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### 1. Câu hiểu lại (Phân rã & Ngữ nghĩa)")
        if decomp:
            st.json(decomp)
        elif out.interpreted_query:
            st.json(out.interpreted_query.to_dict())
        else:
            st.write(out.details.get("interpretation") or "(Không có)")

    with c2:
        st.markdown("### 2. Kết quả số & Trạng thái")
        st.metric("Trạng thái", out.status.value)
        st.metric("Giá trị chuẩn hóa", _format_value(out.value, out.unit))
        st.write(f"**Mã:** `{out.ticker}` · **Kỳ:** `{out.period}` · **Chỉ số:** `{out.metric}` · **Nhánh:** `{out.pipeline}`")
        if out.candidates:
            st.info(f"Ứng viên làm rõ: {', '.join(out.candidates)}")

    st.markdown("### 3. Từng bước phép tính & Công thức áp dụng")
    if out.formula:
        st.code(out.formula, language="text")
    if trace.get("first_error_step"):
        st.warning(f"Bước lỗi đầu tiên được ghi nhận: `{trace['first_error_step']}`")
    if res["step_rows"]:
        st.dataframe(res["step_rows"], use_container_width=True)
    elif out.rows:
        st.dataframe([r.to_dict() for r in out.rows], use_container_width=True)

    st.markdown("### 4. Cảnh báo cụ thể & Khuyến cáo")
    if out.warnings:
        for w in out.warnings:
            st.warning(f"[{w.code.value}] ({w.ticker or '-'} · {w.period or '-'} · {w.item_code or '-'}) {w.message}")
    else:
        st.success("Không phát sinh cảnh báo số liệu.")
    if out.message:
        st.write(out.message)
    st.caption(res["disclaimer"])

    st.markdown("### 5. Ô đầu vào và báo cáo nguồn")
    reproduction = res.get("reproduction", {})
    snapshot_used = reproduction.get("source_mode") == "snapshot_csv"
    input_rows = attach_source_locators(res["input_rows"], locators if snapshot_used else {})
    if input_rows:
        n_srid = sum(1 for row in input_rows if row["source_report_id"] != "(chưa gắn mã báo cáo)")
        n_pdf = sum(1 for row in input_rows if row["pdf_url"])
        st.caption(f"{len(input_rows)} ô đầu vào · {n_srid} có mã báo cáo · {n_pdf} có liên kết PDF đối chiếu.")
        st.dataframe(input_rows, use_container_width=True, column_config={"pdf_url": st.column_config.LinkColumn("PDF nguồn")})
    else:
        st.write("Không có ô số đầu vào được truy xuất (ví dụ: câu hỏi lại trước khi tra cứu hoặc thiếu toàn bộ ô).")

    st.download_button(
        "Tải hồ sơ tái lập (JSON)",
        json.dumps({"reproduction": reproduction, "locator_sha256": locator_sha256 if snapshot_used else None,
                    "output": res["output_dict"], "input_rows": input_rows, "step_rows": res["step_rows"],
                    "log_record": res.get("log_record")},
                   ensure_ascii=False, indent=2),
        file_name="m5-trace.json", mime="application/json",
    )

    attempts = out.details.get("c_attempts") or []
    if attempts:
        with st.expander(f"Lịch sử kiểm tra & tự sửa ({len(attempts)} lỗi đã bắt trước khi đạt)"):
            st.json(attempts)

    if res.get("log_record"):
        with st.expander("Chi tiết vận hành LLM (Số lượt gọi, Token, Độ trễ, Phiên bản)"):
            st.json(res["log_record"])
    elif out.execution_meta:
        with st.expander("Thông tin vận hành (Model, Seed, Độ trễ, Token)"):
            st.json(out.execution_meta.to_dict())


if __name__ == "__main__":
    main()
