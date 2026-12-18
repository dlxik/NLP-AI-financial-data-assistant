# TV3 — Phân nhóm lỗi Giao diện & Hành vi A/B và Khuyến nghị Thử nghiệm 27B (GĐ4)

- **Ngày lập:** 18/12/2026 · **Thành viên:** Lanh (TV3)
- **Căn cứ:** [ke-hoach-cai-thien-gd4.md](./ke-hoach-cai-thien-gd4.md), log tập Dev GĐ3 tại [runs/phase3_dev/](../../runs/phase3_dev/) (`38` câu thật VN30, `qwen2.5:3b`), và tổng hợp hậu kiểm `798/798` lượt (`runs/phase4/slide12-replay-001/`, SHA-256 `11279d09313716299431f2bcd7cb50603c9d4beded3d72aeb269a15ba2f8ea96`, trích từ bảng mục 1 kế hoạch GĐ4). Không mở hoặc trích bất kỳ câu Test/Gold bí mật nào.

---

## 1. Phân nhóm lỗi A/B (Đối chứng cố định GĐ3–GĐ4)

### 1.1. Tổng hợp số liệu quan sát được

| Nguồn đánh giá | Phương pháp | Kết quả chính | Phân bố trạng thái & lỗi chính |
|---|---|---|---|
| **Hậu kiểm 42 câu (`slide12-replay-001`)** | **A (sau sửa)** | `3/126` hành vi đúng, `0%` `(A−W)/N` | `93` `ok` + `24` `empty_valid` = **`117/126` lượt sai âm thầm** |
| **Hậu kiểm 42 câu (`slide12-replay-001`)** | **B (sau sửa)** | `0%` `(A−W)/N` | **`89` `runtime_error` + `6` `json_parse_error`** (`95/126` lỗi thực thi) |
| **Dev GĐ3 (`38` câu, `runs/phase3_dev`)** | **A (`qwen2.5:3b`)** | `0/38` đúng (`38/38` sai âm thầm) | `33` `ok`, `5` `empty_valid`; trung bình `7.474,5 ms/câu`, `73` lượt gọi |
| **Dev GĐ3 (`38` câu, `runs/phase3_dev`)** | **B (`qwen2.5:3b`)** | `2/38` đúng (`25/38` sai âm thầm) | `27` `ok`, **`9` `runtime_error`**, `2` hỏi thừa (`needs_clarification`); `2.449,3 ms/câu`, `63` lượt gọi |
| **Dev GĐ3 đối chiếu** | **C1 (`qwen2.5:3b`)** | `14/38` đúng (`36,8%`) | `12` sai dung sai, `6` `c_language_error`, `6` `not_applicable`; `2.681,9 ms/câu` |
| **Dev GĐ3 đối chiếu** | **B0 (quy tắc)** | `24/38` đúng (`63,2%`) | `14` sai giá trị ngoài dung sai (sai khác phiên bản Snapshot/Dev) |

Chi tiết lỗi ghi nhận trong log Dev (`38` câu) của A và B:
- **Phương pháp A (`38` câu lỗi):** `22` ca `metric mismatch; value outside tolerance`, `6` ca `metric + period + value`, `5` ca `period + value`, `4` ca `empty_valid + answer_type + metric`, `1` ca `empty_valid + answer_type`.
- **Phương pháp B (`9` `runtime_error`):** `4` `TransformError` (`ttm` áp dụng cho `liabilities_to_equity`), `2` `ValueError` (truyền `'20231231'` thay vì `'2023Q4'`), `2` `AttributeError` (`MetricResult` gọi nhầm thuộc tính), `1` `KeyError` (`'data'`). Ngoài ra có `14` ca lệch `metric` / `period` / `unit` ở bước xuất.

### 1.2. Hai nhóm nguyên nhân gốc (theo mục tiêu phân nhóm tại dòng 16 kế hoạch GĐ4)

1. **Nhóm lỗi Giao diện (Interface / Adapter Mismatches):**
   - **Khoảng trống prompt B với API Semantic Layer:** Prompt B không nêu rõ kỳ truyền vào `get_metric(...)` bắt buộc dạng `YYYYQn` (kèm `transform='ytd'` cho cả năm), Ví dụ 5 lại dùng `'FY2024'`, danh sách `transform` thiếu `'ytd_yoy_pp'`, và không mô tả schema thuộc tính của `MetricResult` / `to_dict(res)` → gây trực tiếp chuỗi `TransformError`, `ValueError`, `AttributeError`, `KeyError` (khớp đúng cơ chế `89 runtime_error` ở hậu kiểm và `9/38` ở Dev).
   - **Lệch chuẩn nhãn đầu ra giữa A/B và B0/C:** Nhánh passthrough ở `_normalize_semantic_payload` bỏ qua `normalize_period_label` và `normalize_metric_for_eval` khi đầu ra đã có `answer_type` hoặc ở 5 dạng hậu tố (`_yoy_delta`, `_ttm`, `_ytd_yoy_pp`, `stock`, `ratio_stock`), tạo lỗi `metric mismatch` và `period mismatch` ngay cả khi phép tính số học đúng.
2. **Nhóm lỗi Hành vi & Tự sửa (Behavioral & Repair Amplification):**
   - **Hiệu ứng "sửa lỗi chạy nhưng tăng sai âm thầm" ở A:** Vòng `repair` của A chỉ phản hồi lỗi cú pháp/sandbox Python (ví dụ `IndexError`, `KeyError`). Khi model sửa được đoạn Pandas để không còn exception, A lập tức xuất `status='ok'` (tự đặt `metric`, lọc sai dòng/kỳ/phiên bản) hoặc `status='empty_valid'` (`5/38` trên Dev, `24/126` trên hậu kiểm) khiến tỷ lệ sai âm thầm vọt lên mức cực đại (`38/38` trên Dev, `117/126` trên hậu kiểm).
   - **Lựa chọn kiến trúc GĐ4:** Cố định A và B làm đối chứng, **không đầu tư tinh chỉnh thêm A/B**, dồn toàn bộ thời gian cải thiện cho nhánh **C2.2 (phân rã câu hỏi → kế hoạch truy vấn con → kiểm tra trước thực thi)**.

---

## 2. Đánh giá phần cứng & Khuyến nghị thử nghiệm mô hình 27B song song

### 2.1. Thông số phần cứng thực tế đo được trên máy TV3 (ngày 18/12/2026)
- **Hệ điều hành & RAM:** Windows 11 Pro · Tổng RAM **`16.069 MB` (`16 GB`)**, RAM khả dụng khi chạy bình thường còn khoảng **`2.754 MB`**.
- **GPU:** `NVIDIA GeForce RTX 3050 Laptop` với **`4.096 MiB` (`4 GB`) VRAM**.
- **Ollama cục bộ hiện có:** Chỉ cài sẵn `qwen2.5:3b` (`1.9 GB`); chưa có mô hình 27B và chưa cấu hình khóa API trong `.env`.

### 2.2. Khuyến nghị kỹ thuật & phương pháp luận
- **Không kéo (pull) hay chạy mô hình 27B cục bộ trên máy này:** Một mô hình 27B lượng tử hóa 4-bit (`Q4_K_M`) nặng khoảng `16–18 GB` (chưa tính KV cache 8K context) — vượt xa `4 GB VRAM` và `16 GB RAM`, sẽ gây tràn RAM/swap rất nặng hoặc không nạp nổi.
- **Không đổi nhánh chính khỏi `qwen2.5:3b` trước khi xong mốc N6–N7:** Theo `ke-hoach-cai-thien-gd4.md`, trục so sánh chính `C1 / C2.1 / C2.2` phải giữ cố định `qwen2.5:3b`, cùng `seed`, cùng ngân sách lượt gọi và cùng `Snapshot` để tách riêng tác dụng của kiến trúc *Sub-query + Verifier + Semantic Layer*.
- **Nên chạy 27B song song như một thí nghiệm đối chứng phụ trên 12–15 câu Dev phân tầng (qua API tương thích OpenAI / Colab / Kaggle / máy ≥ 24 GB VRAM):**
  - Giúp trả lời trực tiếp hai câu hỏi nghiên cứu giá trị khi báo cáo giảng viên: *(1) Mô hình 27B ở cấu hình `C1` (không phân rã) có vượt được các câu ghép nhiều bước không?* và *(2) `qwen2.5:3b + C2.2 (Sub-query + Verifier + Semantic Layer)` có tiệm cận hoặc vượt `27B + C1` không?*
  - Mẫu cấu hình mẫu cho 27B đã chuẩn bị sẵn tại [llm.phase4.27b.example.json](../../configs/llm.phase4.27b.example.json) (dùng biến môi trường `LLM_27B_API_KEY`, không lưu key trong repo).
  - Lệnh chạy thử 12 câu Dev phân tầng khi có endpoint 27B:
    ```powershell
    $env:LLM_27B_API_KEY = "<API_KEY_CUA_BAN>"
    python scripts/run_phase4_c22_eval.py `
      --facts data/snapshots/v1.0/fact_financials_vn30_v1.0.csv `
      --wide-csv data/snapshots/v1.0/fact_financials_wide_v1.0.csv `
      --config configs/llm.phase4.27b.example.json `
      --methods C1,C2.2 `
      --modes first_pass,repair `
      --seeds 11 `
      --sample-size 12 `
      --out-dir runs/phase4/c22-pilot-27b-dev12
    ```
