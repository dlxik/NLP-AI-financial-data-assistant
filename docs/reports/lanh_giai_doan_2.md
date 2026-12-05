# Tổng kết tiến độ Giai đoạn 2 — Thành viên TV3 (Lanh)

- **Vai trò:** TV3 — LLM Pipeline, Sandbox & Demo Engineer ([`kehoach.md`](../../kehoach.md))
- **Nhánh Git:** `lanh` (đồng bộ với `origin/main` ngày 05/12/2026)
- **Phạm vi:** Giai đoạn 2 — Sandbox v1.0, Hệ thống A & B sẵn sàng chạy batch

---

## 1. Các đầu việc đã hoàn thành (độc lập trong Giai đoạn 2)

1. **Nâng cấp Sandbox thực thi lên v1.0 ([`sandbox.py`](../../src/fin_assistant/pipelines/sandbox.py)):**
   - Giữ cơ chế cô lập tiến trình con (`python -I`), thư mục làm việc tạm tự dọn (`ignore_cleanup_errors=True`), biến môi trường tối giản (loại bỏ API key, giới hạn thread OpenBLAS/OMP), khóa mạng (`socket`, `urllib.request`), khóa ghi tập tin và giới hạn đọc trong `allowed_read_dirs`, timeout kill process tree và giới hạn RAM/CPU.
   - Siết chặt AST cho Pandas: chặn `pd.eval`, `df.eval`, `df.query`, `read_pickle`/`to_pickle`, `read_sql`/`to_sql`, `to_csv`/`to_json`/`to_parquet`/`to_excel`..., chặn truy cập frame/generator (`gi_frame`, `cr_frame`, `f_globals`, `func_globals`, `__subclasses__`, `getattr`) và chặn 3-arg `type()`, chặn `import fin_assistant`.
   - Hỗ trợ nạp sẵn `df` (cho Phương pháp A) và chế độ `enable_semantic=True` (cho Phương pháp B) tiêm sẵn các hàm chỉ đọc `get_metric`, `get_metric_multi`, `rank`, `screen`, `to_dict` gắn với `FactStore` cô lập.

2. **Chuẩn bị bảng wide & đặc tả văn bản cho Phương pháp A ([`wide_table.py`](../../src/fin_assistant/pipelines/wide_table.py)):**
   - Cài đặt `build_wide_table(facts_df, companies_df, as_of=...)`: chuyển bảng long `fact_financials` sang bảng wide format chuẩn hóa (`net_revenue`, `gross_profit`, `npat`, `npat_parent`, `total_assets`, `total_liabilities`, `equity_total`, `nci`, `equity_parent`, `bank_interest_income`, `net_interest_income`, `total_operating_income`), giữ quy tắc thời gian `as_of_date <= as_of` (T1) và chọn `report_version` mới nhất (T2), kèm `source_refs_json`.
   - Soạn `WIDE_SCHEMA_AND_FORMULAS_TEXT`: chỉ mô tả schema bảng wide và công thức/quy tắc số liệu khó bằng văn bản theo đúng thiết kế Phương pháp A.

3. **Cài đặt hoàn chỉnh Phương pháp A & Phương pháp B ([`methods.py`](../../src/fin_assistant/pipelines/methods.py)):**
   - `MethodAPipeline`: LLM sinh code Pandas trực tiếp trên bảng wide `df`, dùng tập few-shot từ các câu mẫu giả lập (`SYN_A`, `SYN_BANK`), thực thi trong Sandbox v1.0 (`enable_semantic=False`).
   - `MethodBPipeline`: LLM sinh code Pandas kết hợp gọi hàm Semantic Layer của TV2 trong Sandbox v1.0 (`enable_semantic=True`), tự động chuẩn hóa kết quả `MetricResult`/`MultiResult` sang `PipelineOutput`.
   - Cả hai dùng chung `LLMConfig` (model, `seed`, `temperature`), hỗ trợ chế độ 1 lượt (`max_repair_calls=0`) lẫn tự sửa có ngân sách (`max_repair_calls > 0`), ghi log JSONL qua `RunLogger` và xuất `to_scorer_record()` tương thích Bộ chấm v1 (TV5).
   - Cập nhật `create_llm_client` trong [`llm_client.py`](../../src/fin_assistant/pipelines/llm_client.py) hỗ trợ `provider="ollama"` cùng [`configs/llm.ollama.json`](../../configs/llm.ollama.json).

4. **Adapter Dev GĐ2 & Script chạy batch ([`adapters.py`](../../src/fin_assistant/pipelines/adapters.py), [`run_phase2_ab.py`](../../scripts/run_phase2_ab.py)):**
   - Bổ sung `dev_case_to_gold_dict` chuyển toàn bộ 58 câu Dev GĐ2 (`benchmark/dev/phase2/cases.json` + `real-cases.json`) sang `GoldCase` của TV5.
   - Tạo `scripts/run_phase2_ab.py` hỗ trợ chạy batch cả Phương pháp A và B ở chế độ `--mock` hoặc `--live`.

5. **Bộ test bảo mật Sandbox & Phương pháp A/B ([`test_sandbox_v1.py`](../../tests/pipelines/test_sandbox_v1.py), [`test_methods_ab.py`](../../tests/pipelines/test_methods_ab.py)):**
   - Kiểm chứng chặn path traversal (`../`), `pd.eval`/`df.query`/`read_pickle`/`to_csv`, thoát frame/dunder, rò rỉ biến môi trường bí mật, gọi `fin_assistant`, chạy A & B end-to-end với TV5 `score_batch`, tự sửa lỗi cú pháp theo ngân sách, và chuyển đổi 58/58 câu Dev GĐ2.

6. **Vá lỗi bảo mật `TV5-SEC-01` ([`sandbox.py`](../../src/fin_assistant/pipelines/sandbox.py), [`test_sandbox_tv5_security.py`](../../tests/pipelines/test_sandbox_tv5_security.py)):**
   - Xử lý triệt để đường rò `pd.io.common.os.open` / đọc tệp ngoài `allowed_read_dirs` do TV5 phát hiện:
     - AST guard chặn truy cập thuộc tính module hệ thống trên đối tượng (`os`, `_os`, `posix`, `nt`, `sys`, `subprocess`, `socket`, `ctypes`, `shutil`, `pathlib`, `importlib`, `builtins`, `winreg`, `_io`).
     - Tầng runtime khóa trực tiếp `os.open`, `os.fdopen`, `os.listdir`, `os.scandir`, `os.system`, `os.environ`, `io.FileIO`, và `builtins.__import__` theo allowlist.
     - Cài immutable CPython audit hook (`sys.addaudithook`) kiểm soát ở mức runtime/C mọi sự kiện `open`, `os.listdir`/`scandir`, `subprocess.*`, `socket.*`, `ctypes.*`, `winreg.*` và `sys._getframe`.
   - Đã bỏ `xfail` trong `tests/pipelines/test_sandbox_tv5_security.py` và bổ sung test kiểm chứng riêng tầng runtime (`test_sandbox_runtime_audit_hook_blocks_os_open_even_without_ast_attr_guard`) — **chờ TV5 (Linh) kiểm tra xác nhận lại**.

7. **Xử lý hồi quy `TV5-REG-02` khác biệt phiên bản Python/Pandas ([`sandbox.py`](../../src/fin_assistant/pipelines/sandbox.py)):**
   - **Nguyên nhân:** Trên môi trường Python 3.14.4 + Pandas 3.0.3 (máy Lanh), `warnings`/Pandas dùng `sys._getframemodulename` nên không chạm `sys._getframe`. Trên Python 3.10–3.13 / Pandas cũ hơn (máy Linh), `pd.DataFrame` và `pd.read_csv` gọi `sys._getframe` nội bộ, dẫn tới lỗi `Operation 'sys._getframe' is disabled in sandbox` ở 3 ca test.
   - **Cách sửa:** Trong `_sandbox_audit_hook`, khi gặp `sys._getframe`, kiểm tra trực tiếp `co_filename` của frame gọi (`_orig_getframe(1)`): cho phép nếu lời gọi đến từ thư viện chuẩn / `site-packages` (`_runtime_code_roots`), và vẫn chặn (`PermissionError` / `security_violation`) nếu đến từ mã người dùng (`<sandbox>`) hoặc nguồn ngoài vùng tin cậy.

---

## 2. Các phần còn chờ thành viên khác ở Cổng Giai đoạn 2

| Hạng mục còn chờ | Phụ thuộc vào ai | Chi tiết |
|---|---|---|
| **Snapshot v1.0 (≥5 năm, toàn bộ VN30 đủ điều kiện) & bảng wide chính thức** | **TV1 (Chi)** | Hiện repo mới có bảng bằng chứng 27 ô; khi TV1 đóng băng Snapshot v1.0 và xuất bảng wide/long chính thức, Phương pháp A & B chỉ cần trỏ `--facts` tới Snapshot v1.0. |
| **Kiểm thử xâm nhập/bảo mật độc lập cho Sandbox v1.0** | **TV5 (Linh)** | Bộ test tự động của TV3 đã chạy đạt; chờ TV5 thực hiện kiểm thử bảo mật độc lập và ghi nhận biên bản tại Cổng GĐ2. |
| **Chạy batch A & B trên tập Dev bằng model Ollama thật (`--live`)** | **Hạ tầng chạy Ollama & TV4/TV5** | Chờ chạy `python scripts/run_phase2_ab.py --live` trên máy có Ollama (`qwen2.5:3b`) khi Snapshot v1.0 và 58 câu Dev sẵn sàng. |
