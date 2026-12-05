# Tổng kết tiến độ Giai đoạn 3 — Thành viên TV3 (Lanh)

- **Vai trò:** TV3 — LLM Pipeline, Sandbox & Demo Engineer ([`kehoach.md`](../../kehoach.md))
- **Nhánh Git:** `lanh`
- **Phạm vi:** Giai đoạn 3 — Tối ưu prompt A/B, thí nghiệm phụ B1/D, đóng gói chạy 4 hệ thống + giao thức Test mù

---

## 1. Các đầu việc đã làm xong (phần làm được ngay trong GĐ3)

1. **Tinh chỉnh prompt giả lập cho A/B & Hỗ trợ Phương pháp C ([`methods.py`](../../src/fin_assistant/pipelines/methods.py)):**
   - Bổ sung ví dụ mẫu giả lập (`SYN_A`) cho ROE TTM cổ đông mẹ + kiểm tra vốn chủ âm ở Phương pháp A.
   - Thêm `MethodCPipeline` kết nối `Query.json_schema()` + `semantic.query.execute()` → `PipelineOutput`, hỗ trợ đồng bộ 4 hệ thống chính (`B0`, `A`, `B`, `C`) qua cùng `LLMConfig`.
   - Hỗ trợ `seed_override`, `max_repair_calls_override`, và lưu toàn bộ transcript nhiều lượt gọi trong `raw_response` (JSON array khi `num_llm_calls > 1`) đúng yêu cầu `benchmark/phase3/README.md`.

2. **Cài đặt thí nghiệm phụ B1 & D ([`auxiliary.py`](../../src/fin_assistant/pipelines/auxiliary.py)):**
   - **B1 (`MethodB1Pipeline`):** đưa nguyên văn toàn bộ bảng CSV thô vào prompt (tuyệt đối không lọc dòng theo đáp án), ước lượng token và phát hiện/ghi nhận rõ `error_type = "context_window_exceeded"` khi vượt `context_window_tokens`.
   - **D (`MethodDPipeline`):** LLM sinh câu lệnh SQL chỉ đọc trên DuckDB (khi có `duckdb` + `duckdb_path`) hoặc SQLite in-memory `PRAGMA query_only = ON`, kèm `validate_readonly_sql` chỉ cho phép duy nhất 1 câu `SELECT`/`WITH` (chặn `INSERT`/`UPDATE`/`DELETE`/`DROP`/`PRAGMA`/`ATTACH` và nhiều câu lệnh).

3. **Đóng gói chạy 4 hệ thống (`B0, A, B, C`) theo giao thức GĐ3 ([`phase3_runner.py`](../../src/fin_assistant/pipelines/phase3_runner.py), [`run_phase3_experiment.py`](../../scripts/run_phase3_experiment.py), [`Dockerfile.runner`](../../docker/Dockerfile.runner)):**
   - Đọc trực tiếp `plan.json` và `questions.for-runner.json` do `benchmark/phase3/protocol.mjs prepare` sinh ra (tuyệt đối không đọc Gold).
   - Hỗ trợ đủ 2 chế độ: `first_pass` (`max_llm_calls <= 1`, hoặc `0` với B0) và `repair` (tự sửa theo ngân sách `max_llm_calls` của job).
   - Tính chi phí ước tính `estimate_cost_usd` trong [`config.py`](../../src/fin_assistant/pipelines/config.py) chỉ khi đã khai báo đơn giá (không tự gán `cost=0` khi chưa biết).
   - Xuất JSONL chuẩn khớp 100% kiểm tra `node benchmark/phase3/protocol.mjs collect` (đã test chéo trực tiếp với `protocol.mjs` qua Node).
   - Đóng gói [`docker/Dockerfile.runner`](../../docker/Dockerfile.runner) chạy độc lập chỉ đọc Snapshot mount từ ngoài.

---

## 2. Các phần còn chờ thành viên khác ở Giai đoạn 3

| Hạng mục còn chờ | Phụ thuộc vào ai | Chi tiết |
|---|---|---|
| **Bản đóng băng Phương pháp C hoàn chỉnh & prompt/coverage** | **TV2 (Cúc)** | `MethodCPipeline` đã sẵn sàng cắm vào runner thống nhất; cần bộ prompt chính thức của TV2 (và ghi nhận câu không biểu đạt được) khi TV2 hoàn tất Phương pháp C. |
| **Snapshot v1.0 & Database DuckDB cho D / CSV thô cho B1** | **TV1 (Chi)** | Khi TV1 bàn giao Snapshot v1.0, CSV thô và file `.duckdb`, truyền trực tiếp vào `--facts` / `duckdb_path` để chạy B1 và D. |
| **Chốt cấu hình đóng băng (`runs/phase3-config.json`) & Chạy mù tập Test** | **Cả nhóm & TV4 (Hiền)** | Cần chốt thông số LLM chung (`seeds`, `repair_max_calls`, hash artifact/prompt/snapshot, các chữ ký nghiệm thu GĐ2) để TV4 chạy `protocol.mjs prepare` và vận hành các lần chạy chính thức trên tập Test niêm phong. |
| **Chấm & Bootstrap theo họ câu** | **TV5 (Linh)** | Sau khi TV4 chạy mù và thu log qua `protocol.mjs collect`, bàn giao cho TV5 chấm 4 đại lượng và Bootstrap. |
