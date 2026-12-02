# Tổng kết tiến độ Giai đoạn 1 — Thành viên TV3 (Lanh)

- **Vai trò:** TV3 — LLM Pipeline, Sandbox & Demo Engineer ([`kehoach.md`](../../kehoach.md))
- **Nhánh Git:** `lanh` (đã kéo và tích hợp với `origin/main` ngày 30/11/2026)
- **Phạm vi:** Giai đoạn 1 — Khởi tạo, Pilot & Khóa bộ chấm (Tuần 1–3)

---

## 1. Các đầu việc đã làm xong

1. **Khung cấu hình LLM thử nghiệm & Client đa nhà cung cấp:**
   - Tạo [`configs/llm.pilot.json`](../../configs/llm.pilot.json) với các tham số cố định (`temperature = 0.0`, `seed = 42`, `max_tokens = 1024`, `timeout_sec = 30.0`, `max_retries = 2`, `log_format = "jsonl"`).
   - Tạo [`src/fin_assistant/pipelines/config.py`](../../src/fin_assistant/pipelines/config.py) (`LLMConfig`, `load_llm_config`) kiểm tra tham số hợp lệ và chặn lưu API key/secret trong file config (đọc qua `.env` / biến môi trường).
   - Tạo [`src/fin_assistant/pipelines/llm_client.py`](../../src/fin_assistant/pipelines/llm_client.py) gồm `MockLLMClient` (chạy offline xác định), `OpenAICompatibleClient`, `GeminiClient` và hàm `create_llm_client(config)` sẵn sàng cho bất kỳ provider nào nhóm chọn.

2. **Chốt Đặc tả Output Contract v0.1 & Bộ kiểm tra hợp lệ:**
   - Cập nhật [`docs/specs/output-contract.md`](../specs/output-contract.md) và [`src/fin_assistant/pipelines/contract.py`](../../src/fin_assistant/pipelines/contract.py):
     - Đồng bộ đủ **6 `Status`** (`ok`, `empty_valid`, `missing_data`, `not_meaningful`, `needs_clarification`, `not_applicable`) và **19 `WarnCode`** khớp 100% với `src/fin_assistant/semantic/result.py` của TV2.
     - Chốt 3 điểm phối hợp với TV5:
       1. **Khóa ghép bảng mặc định:** `DEFAULT_ROW_KEY_FIELDS = ("ticker", "period")`.
       2. **Đơn vị chuẩn (`unit`):** `"ratio"` (thập phân 0..1) cho tỷ lệ/tăng trưởng, `"VND"` cho tiền tệ, `"pp"` cho điểm phần trăm, `"times"` cho hệ số lần.
       3. **Ca lỗi parse JSON / lỗi Sandbox:** tạo bản ghi qua `make_invalid_prediction_record(...)` (`status: null`, kèm `error_type`) để Bộ chấm TV5 vẫn tính vào mẫu số `N` là prediction không hợp lệ.
     - `validate_output_contract` kiểm tra ràng buộc `status`–`value`–`rows`–`candidates` và loại bỏ cảnh báo chung chung thiếu `ticker`, `period`, hoặc `item_code`.

3. **Adapter nối TV2 (`B0Answer`) / TV4 (`pct` & cảnh báo) → Output Contract v0.1:**
   - Tạo [`src/fin_assistant/pipelines/adapters.py`](../../src/fin_assistant/pipelines/adapters.py):
     - `b0_answer_to_pipeline_output(...)`: chuyển `B0Answer` (gồm cả `MetricResult`, `MultiResult`, ca parser từ chối khi `result=None`, và rút gọn rank 1 dòng P25/P26 thành `answer_type="single"`).
     - Chuẩn hóa nhãn kỳ TV2 (`Q4/2024` → `2024Q4`, `ytd` Q4 → `FY2024`, `ytd` Q3 → `9M2024`, `roe_total` Q4 → `TTM@2024-12-31`), đồng bộ cả nhãn kỳ trong `warnings` trùng kỳ kết quả (giúp P18/P19 khớp Gold).
     - Ánh xạ ứng viên ngân hàng (`bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income`), đơn vị `pct` → `ratio` (`normalize_tv4_unit`), và mã cảnh báo nguồn TV4 (`normalize_tv4_warn_code`).

4. **Sandbox v0.1 thực thi cô lập mức cơ bản:**
   - Cài đặt [`src/fin_assistant/pipelines/sandbox.py`](../../src/fin_assistant/pipelines/sandbox.py) (`SandboxExecutor`, `SandboxConfig`, `SandboxResult`): kiểm tra tĩnh AST (allowlist module, chặn import/built-in/dunder nguy hiểm), tách tiến trình con `python -I`, env tối giản (xóa API key, giới hạn thread OpenBLAS/OMP), khóa mạng (`socket`, `urllib.request`), khóa ghi file & giới hạn đọc trong `allowed_read_dirs`, timeout (dừng cây tiến trình), và giới hạn RAM/CPU (Windows Job Object / `resource.setrlimit`).

5. **Pipeline Runner, Logging JSONL & Chạy thử tích hợp 30 câu Pilot:**
   - Cài đặt [`src/fin_assistant/pipelines/logging.py`](../../src/fin_assistant/pipelines/logging.py) (`RunLogger`) và [`src/fin_assistant/pipelines/runner.py`](../../src/fin_assistant/pipelines/runner.py) (`PilotPipelineRunner`, kèm `to_scorer_record()`).
   - Tạo [`scripts/run_tv3_pilot_check.py`](../../scripts/run_tv3_pilot_check.py) (5 ví dụ × 3 lần lặp với `MockLLMClient`: 15/15 hợp lệ, `format_stability_rate = 1.0`).
   - Tạo [`scripts/run_pilot_integration.py`](../../scripts/run_pilot_integration.py) chạy trọn luồng **TV1 (`tv4_evidence_fact_financials_v0.1.csv`) → TV2 (`B0System`, `policy="default"`) → TV3 (`b0_answer_to_pipeline_output`) → TV5 (`score_batch` trên 30 câu `benchmark/phase1/evaluation/gold.json` và 4 ca `attack_cases.json`)**:
     - Hợp lệ Output Contract: **30/30** (`contract_errors = {}`).
     - Kết quả Bộ chấm TV5 trên B0 baseline (`N = 30`): `A = 19` (`A/N = 63,33%`), `W = 6` (`W/A = 31,58%`), `(A-W)/N = 43,33%`, `silent_wrong_count = 6`, `behavior_accuracy = 50,00%` (`15/30`), `unnecessary_clarification_count = 0`, `row_accuracy = 60,00%` (`3/5`).
     - Bộ 4 ca tấn công `attack_cases.json`: tất cả đều có `behavior_accuracy < 1.0` (`swapped_period: 0.0`, `swapped_ticker_values: 0.0`, `generic_warning_hides_error: 0.0`, `always_clarify: 0.5`).

---

## 2. Các phần còn chờ chốt trước Phase Gate Giai đoạn 1

| Hạng mục còn chờ | Phụ thuộc vào ai | Chi tiết cần chốt |
|---|---|---|
| **Chốt model/provider LLM thật & chạy `--live`** | **Cả nhóm** | [`configs/llm.pilot.json`](../../configs/llm.pilot.json) vẫn đang ở `provider = "mock"`, `model = "TBD_TEAM_LOCK"`, `api_version = "TBD_TEAM_LOCK"`. Cần nhóm thống nhất provider (`openai_compatible` hoặc `gemini`), tên model, phiên bản API và API key (`.env`) để chạy `scripts/run_tv3_pilot_check.py --live` đo độ ổn định định dạng trên LLM thật. |
| **Xác nhận 3 điểm tinh chỉnh giao diện TV4/TV5** | **TV5 (Linh)** & **TV4 (Hiền)** | 1. **Kỳ cảnh báo của P28:** Gold P28 đặt `period = "2023-12-31"` trong khi Semantic/Adapter định vị kỳ thiếu là `"2023Q4"` (`Q4/2023`), khiến `evaluation/warnings.py` so khớp chuỗi khác nhau.<br>2. **Token ứng viên ngân hàng:** TV4 `evaluation/gold.json` dùng `net_interest_income` / `total_operating_income`, còn fixture `attack_cases.json` của TV5 dùng `bank_nii` / `bank_toi` — cần thống nhất dùng một bộ token chung.<br>3. **Xác nhận biên bản Phase Gate:** TV5 kiểm tra độc lập mẫu Gold từ PDF gốc và chạy phiên tấn công bộ chấm chính thức. |
| **Ghi nhận lỗi B0 phát hiện qua chạy thử 30 câu** | **TV2 (Cúc)** *(tham khảo)* | Qua chạy thử tích hợp, B0 hiện chưa xử lý được 15/30 câu: P10–P12 (nhầm YoY cả năm thành YoY Q4), P13–P17/P28/P29 (từ chối câu có mô tả công thức nhiều chỉ số), P20–P22 (chính sách mặc định/thiếu kỳ), P23 (nhầm chênh lệch VND thành YoY), P30 (snapshot chưa có ô YTD Q3 riêng). |
