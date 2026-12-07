# Tổng kết tiến độ Giai đoạn 3 — Thành viên TV3 (Lanh)

- **Vai trò:** TV3 — LLM Pipeline, Sandbox & Demo Engineer ([`kehoach.md`](../../kehoach.md))
- **Nhánh Git:** `lanh` (đã kéo và tích hợp với `origin/main` ở `f2384f0`)
- **Phạm vi:** Giai đoạn 3 — Tương thích Snapshot v1.0, tối ưu A/B trên Dev, thí nghiệm phụ B1/D, đóng gói bản build & giao thức Test mù

---

## 1. Các đầu việc đã hoàn thành trong Giai đoạn 3

1. **Tương thích hoàn chỉnh với Snapshot v1.0 của TV1 ([`wide_table.py`](../../src/fin_assistant/pipelines/wide_table.py)):**
   - Mở rộng `WIDE_METRIC_COLUMNS` đủ 15 cột giá trị chuẩn hóa của `vn30_etl.py` (thêm `operating_cash_flow`, `investing_cash_flow`, `financing_cash_flow` và cặp tên `net_income_total`/`net_income_parent`).
   - Cài đặt `normalize_wide_dataframe(wide_df, as_of=...)`: nhận trực tiếp CSV bảng wide `fact_financials_wide_v1.0.csv` của TV1 (`entity_group` → `group`, `period_label` → `period`, `consolidation_scope` → `scope`) và lọc chặt `as_of_date <= question_date` để không rò rỉ dữ liệu tương lai ở Phương pháp A.

2. **Tinh chỉnh prompt giả lập cho A/B & Hỗ trợ Phương pháp C ([`methods.py`](../../src/fin_assistant/pipelines/methods.py)):**
   - Bổ sung các ví dụ mẫu giả lập (`SYN_A`, `SYN_B`, `SYN_BANK`) cho ROE TTM cổ đông mẹ + kiểm tra vốn chủ âm, chênh lệch điểm `%` (`pp`) vs `%` tương đối, lọc `empty_valid` 0 dòng, và hỏi làm rõ ngân hàng.
   - Thêm `MethodCPipeline` kết nối `Query.json_schema()` + `semantic.query.execute()` → `PipelineOutput` (hỗ trợ cắm prompt đóng băng của TV2 qua `system_prompt` / `--method-c-prompt`).
   - Hỗ trợ `seed_override`, `max_repair_calls_override`, và lưu đầy đủ transcript đa lượt gọi trong `raw_response` (JSON array khi `num_llm_calls > 1`) đúng yêu cầu `benchmark/phase3/README.md`.

3. **Cài đặt thí nghiệm phụ B1 & D ([`auxiliary.py`](../../src/fin_assistant/pipelines/auxiliary.py)):**
   - **B1 (`MethodB1Pipeline`):** đưa nguyên văn CSV thô (`raw_statements_v1.0.csv` hoặc `fact_financials` CSV) vào prompt (không lọc dòng theo đáp án), ước lượng token và ghi nhận rõ `error_type = "context_window_exceeded"` khi vượt `context_window_tokens`.
   - **D (`MethodDPipeline` + `build_duckdb_from_facts`):** hỗ trợ dựng file `.duckdb` từ Snapshot v1.0 và chạy câu lệnh SQL chỉ đọc trên DuckDB (hoặc SQLite in-memory `PRAGMA query_only = ON`), kèm `validate_readonly_sql` chỉ cho phép duy nhất 1 câu `SELECT`/`WITH`.

4. **Đóng gói chạy thống nhất 4 hệ thống chính + 2 hệ thống phụ & Giao thức Test mù ([`phase3_runner.py`](../../src/fin_assistant/pipelines/phase3_runner.py), [`run_phase3_experiment.py`](../../scripts/run_phase3_experiment.py), [`Dockerfile.runner`](../../docker/Dockerfile.runner)):**
   - `execute_phase3_plan` hỗ trợ đủ **`B0, A, B, C, B1, D`**, đọc `plan.json` và `questions.for-runner.json` do `benchmark/phase3/protocol.mjs prepare` sinh ra (tuyệt đối không đọc Gold), hỗ trợ 2 chế độ `first_pass` và `repair`, xuất JSONL chuẩn khớp 100% kiểm tra `node benchmark/phase3/protocol.mjs collect`.
   - Đóng gói [`configs/llm.phase3.ollama.json`](../../configs/llm.phase3.ollama.json) và script [`scripts/freeze_phase3_builds.py`](../../scripts/freeze_phase3_builds.py) xuất bộ prompt đóng băng ([`configs/prompts/`](../../configs/prompts/)) kèm manifest SHA-256 [`configs/phase3_builds_manifest.json`](../../configs/phase3_builds_manifest.json) tương thích `protocol.mjs verifyConfig`.
   - Tạo script đánh giá tập Dev [`scripts/run_phase3_dev_eval.py`](../../scripts/run_phase3_dev_eval.py) và đồng bộ `dev_case_to_gold_dict` trong [`adapters.py`](../../src/fin_assistant/pipelines/adapters.py) khớp 100% với `benchmark/phase2/export-dev.mjs`.

5. **Kiểm thử tự động đã chạy (sau chỉnh sửa cuối):**
   - `python -m pytest -v tests/pipelines/` (**48/48 passed**): bao gồm `test_phase3_v1_integration.py` (tương thích wide Snapshot v1.0, 6 phương pháp `B0/A/B/C/B1/D`, kiểm tra hash đóng băng + `protocol.mjs verifyConfig`), `test_phase3_auxiliary_and_protocol.py` (kiểm chéo `protocol.mjs collect`), và toàn bộ test bảo mật Sandbox (`TV5-SEC-01`, `TV5-REG-02`).
   - `node --test benchmark/phase3/protocol.test.mjs`: **6/6 passed**.
   - `python -m pytest -q`: **toàn bộ test suite trên repo đạt 100%**.

---

## 2. Các phần còn chờ thành viên khác để chạy Test chính Giai đoạn 3

| Hạng mục còn chờ | Phụ thuộc vào ai | Chi tiết |
|---|---|---|
| **Hoàn tất nghiệm thu Cổng GĐ2 & giải ngân Snapshot v1.0 nội bộ** | **TV1 (Chi)**, **TV4 (Hiền)**, **TV5 (Linh)** | Trên workspace công khai hiện chưa có các file dữ liệu thực `data/snapshots/v1.0/*.csv` (Git ignore) và TV5/TV1/TV4 đang hoàn tất đối chiếu 100 mẫu & rà họ Test–Dev. Khi nhận Snapshot v1.0 cục bộ, chạy ngay `scripts/run_phase3_dev_eval.py` với `--facts` & `--wide-csv` + Ollama `qwen2.5:3b` để đo điểm thật trên 38/58 câu Dev. |
| **Bản prompt/cơ chế Phương pháp C chính thức** | **TV2 (Cúc)** | `MethodCPipeline` và `--method-c-prompt` đã sẵn sàng nhận prompt đóng băng của TV2 để cập nhật lại `configs/prompts/method_c_v1.txt` và `phase3_builds_manifest.json`. |
| **Vận hành chạy mù trên tập Test niêm phong** | **TV4 (Hiền)** & **TV5 (Linh)** | TV4 điền hash Snapshot/Gold/Test và các trường `acceptance` đã ký duyệt vào `runs/phase3-config.json` (từ [`configs/phase3_builds_manifest.json`](../../configs/phase3_builds_manifest.json)), chạy `protocol.mjs prepare`, kích hoạt `scripts/run_phase3_experiment.py`, rồi thu log bằng `protocol.mjs collect` gửi TV5 chấm & Bootstrap. |
