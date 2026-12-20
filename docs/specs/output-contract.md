# Đặc tả Output Contract v0.1 (TV3 — LLM Pipeline)

| | |
|---|---|
| **Phiên bản** | v0.1 — bản chốt tích hợp Giai đoạn 1 (đồng bộ TV2, TV3, TV4, TV5) |
| **Người phụ trách** | TV3 (LLM Pipeline, Sandbox & Demo) |
| **Người tích hợp chính** | TV5 (Bộ chấm v1), TV2 (Semantic Layer B0/B/C) |
| **Mã nguồn & Adapter** | `src/fin_assistant/pipelines/contract.py`, `src/fin_assistant/pipelines/adapters.py` |

---

## 1. Mục tiêu thiết kế

Mọi pipeline trong hệ thống (**B0, A, B, C** và các thí nghiệm phụ **B1, D**) khi chạy trả lời câu hỏi phải xuất JSON theo cùng một **Output Contract** để:
1. **Bộ chấm v1 (TV5)** đọc thống nhất được cả kết quả đơn trị, bảng nhiều mã, phép lọc 0 dòng, và các hành động không trả số (`missing_data`, `not_meaningful`, `needs_clarification`, `not_applicable`).
2. **Kiểm tra cảnh báo cụ thể (TV5):** Tách rõ cảnh báo có nêu đối tượng bị ảnh hưởng (`ticker`, `period`, `item_code`) khỏi cảnh báo chung chung.
3. **Tương thích với TV2 (`MetricResult` / `MultiResult`):** Dùng chung tập `Status`, `WarnCode` và cấu trúc `InputRef` (`source_ref`) để phục vụ ghép B/C ở GĐ2–GĐ3 và Demo truy vết ở GĐ4.

---

## 2. Cấu trúc JSON chuẩn (`PipelineOutput`)

```json
{
  "contract_version": "0.1",
  "question_id": "pilot_001",
  "question_date": "2025-02-15",
  "pipeline": "pilot_llm",
  "status": "ok",
  "answer_type": "single",
  "metric": "net_revenue_yoy",
  "ticker": "MWG",
  "period": "2024Q4",
  "value": 0.0425,
  "unit": "ratio",
  "period_policy": null,
  "rows": [],
  "excluded": [],
  "formula": "(REV(2024Q4) - REV(2023Q4)) / REV(2023Q4)",
  "interpreted_query": {
    "ticker": "MWG",
    "tickers": ["MWG"],
    "metric": "net_revenue",
    "period": "2024Q4",
    "transform": "yoy",
    "scope": "consolidated",
    "assumptions": ["kỳ gần nhất đơn mã theo ngày hỏi 2025-02-15"]
  },
  "inputs": [
    {
      "item_code": "IS.NET_REVENUE",
      "ticker": "MWG",
      "period": "2024Q4",
      "value": 15400000000000.0,
      "unit": "VND",
      "source_ref": "MWG_2024Q4_B02.pdf#p2:L10",
      "report_version": 1,
      "as_of_date": "2025-01-30",
      "is_restated": false,
      "derived_from": null
    }
  ],
  "warnings": [],
  "candidates": [],
  "message": "Tăng trưởng doanh thu thuần YoY quý 4/2024 của MWG là 4,25%.",
  "execution_meta": {
    "model": "TBD_TEAM_LOCK",
    "model_version": "TBD_TEAM_LOCK",
    "seed": 42,
    "temperature": 0.0,
    "num_llm_calls": 1,
    "latency_ms": 412.5,
    "prompt_tokens": 320,
    "completion_tokens": 110,
    "total_tokens": 430,
    "sandbox_used": false,
    "sandbox_ok": null
  },
  "details": {}
}
```

---

## 3. Bảng trạng thái (`status`) và quy tắc ràng buộc

| `status` | Ý nghĩa / Hành động | Tính vào `A` (đã trả lời)? | Ràng buộc bắt buộc |
|---|---|---|---|
| `ok` | Trả số hợp lệ (có thể kèm cảnh báo) | Có | `single`: `value` là số hữu hạn, có `ticker` & `period`. `table`: `rows` khác rỗng và có ≥ 1 dòng `ok`. |
| `empty_valid` | Phép lọc chạy trên dữ liệu đầy đủ, 0 dòng thỏa | Có | `answer_type = "table"`, `value = null`, `rows = []`. |
| `missing_data` | Thiếu ô số đầu vào hoặc kỳ chưa công bố | Không | `value = null`; có cảnh báo (`missing_input` / `not_yet_published`) hoặc `message` giải thích. |
| `not_meaningful` | Không xác định (mẫu số ≤ 0, gần 0, VCSH ≤ 0) | Không | `value = null`; có cảnh báo cụ thể (`negative_equity`, `non_positive_base`, `denominator_near_zero`). |
| `needs_clarification` | Câu hỏi mơ hồ hoặc dùng chỉ tiêu không áp dụng cần làm rõ | Không | `value = null`; `candidates` là danh sách lựa chọn khác rỗng. |
| `not_applicable` | Chỉ tiêu không áp dụng cho nhóm DN / mã ngoài phạm vi | Không | `value = null`; có cảnh báo (`metric_not_applicable` / `out_of_scope_ticker`) hoặc `message`. |

---

## 4. Quy tắc cảnh báo cụ thể (`warnings`)

Mỗi phần tử trong `warnings` có cấu trúc:

```json
{
  "code": "negative_equity",
  "message": "Vốn chủ sở hữu cổ đông công ty mẹ tại 2024Q3 <= 0 (-120 tỷ VND), không tính ROE.",
  "ticker": "HAG",
  "period": "2024Q3",
  "item_code": "BS.EQUITY_PARENT",
  "severity": "warning"
}
```

- **Quy tắc chống cảnh báo chung chung:** Với mọi `warning` có `severity = "warning"` (trừ các cảnh báo tổng hợp cấp bảng `mixed_periods`, `partial_coverage`, `excluded_not_meaningful`), bắt buộc phải có ít nhất một trong các trường định vị `ticker`, `period`, hoặc `item_code`. Validator sẽ đánh lỗi nếu hệ thống chỉ phát cảnh báo chung chung.
- Tập `code` chuẩn dùng chung với TV2 (`src/fin_assistant/semantic/result.py`) gồm **19 mã**: `missing_input`, `not_yet_published`, `out_of_scope_ticker`, `negative_equity`, `non_positive_base`, `denominator_near_zero`, `extreme_value`, `fallback_ending_equity`, `bank_no_net_revenue`, `metric_not_applicable`, `restated_value`, `derived_value`, `newer_period_available`, `mixed_periods`, `partial_coverage`, `excluded_not_meaningful`, `assumption`, `ambiguous_question`, `unsupported_query`.

---

## 5. Các quy ước đã chốt với TV5 & Adapter chuyển đổi (TV2/TV4)

1. **Khóa ghép bảng (`row_key_fields`):** Chốt mặc định `("ticker", "period")` (khớp `GoldCase` và Bộ chấm v1 của TV5).
2. **Đơn vị chuẩn (`unit`):**
   - Tỷ lệ / tăng trưởng tương đối: `"ratio"` (số thập phân, ví dụ `0.0425` cho `4,25%`). Giá trị nguồn TV4 dùng `"pct"` được quy đổi qua `pct / 100` (giữ nguyên Gold gốc TV4, chỉ chuyển ở tầng xuất/adapter).
   - Tiền tệ: `"VND"`; chênh lệch điểm phần trăm: `"pp"`; số lần/hệ số không phải phần trăm: `"times"`.
3. **Biểu diễn kỳ (`period`) & tên chỉ số:**
   - Quý đơn lẻ: `YYYYQn` (vd `2024Q4`). Nhãn hiển thị TV2 `Q4/2024` được adapter chuyển về `2024Q4`.
   - Lũy kế: `FY2024` (YTD tại Q4), `9M2024` (YTD tại Q3). Adapter giữ nguyên phân biệt quý/lũy kế và ánh xạ `net_revenue_ytd` → `net_revenue` khi kỳ đã mang nhãn `FY`/`9M`.
   - ROE/ROA TTM: `TTM@YYYY-MM-DD` (vd `TTM@2024-12-31` tại Q4/2024).
   - Xếp hạng 1 mã (`op="rank"`, `top_n=1` như P25/P26): adapter rút gọn `MultiResult` 1 dòng `ok` thành `answer_type = "single"`.
4. **Quy đổi mã cảnh báo & lựa chọn làm rõ:**
   - TV4 `BANK_REVENUE_UNDEFINED` → `bank_no_net_revenue`; `MISSING_OPENING_EQUITY` → `missing_input`.
   - TV2 `candidates`: `bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income`. Ở **GĐ3** (`phase3_runner.py:178` → `answer_contract` → `labels.candidate_token`; nhánh A/B ở `_normalize_semantic_payload` chuyển thẳng `candidates`), `bank_interest_income` được **giữ nguyên**; adapter pilot **GĐ1** cũ (`adapters.py:21-25` qua `b0_answer_to_pipeline_output`, chỉ dùng ở `scripts/run_pilot_integration.py`) còn đổi sang `interest_income`, không dùng ở GĐ3.
5. **Lỗi parse JSON / lỗi Sandbox khi xuất cho Bộ chấm:**
   - Khi lượt chạy LLM bị hỏng JSON hoặc lỗi Sandbox, runner ghi bản ghi chuẩn `make_invalid_prediction_record(...)` (`status: null`, `answer_type: null`, `metric: null`, kèm `error_type`) để Bộ chấm TV5 vẫn tính câu đó vào mẫu số `N` là không hợp lệ (`answered = false`, `behavior_correct = false`).
6. **Ghi chú kỹ thuật gửi TV5 về P28 (`evaluation/warnings.py`):**
   - Trong `benchmark/phase1/evaluation/gold.json`, `P28` đang đặt `period = "2023-12-31"` (ngày cân đối đầu kỳ thiếu) còn câu gốc hỏi `TTM` cuối 2024 và Semantic Layer của TV2 gắn `warning.period = "Q4/2023"` (`"2023Q4"` sau chuẩn hóa). Vì `has_required_warning` trong `evaluation/warnings.py` đang so khớp chuỗi chính xác `warning_period != period`, cần TV5 thống nhất chuẩn so khớp `2023Q4` ↔ `2023-12-31` (hoặc tách `expected_warning_period` như README của TV4 đã nêu).
7. **`inputs[].source_report_id` (tùy chọn, bổ sung GĐ4 cho Demo truy vết M5 — chờ TV3 duyệt):**
   - Mã báo cáo gốc lấy từ cột `fact_financials.source_report_id` của TV1 (vd `FPT_2024Q4_CONSOL_ORIGINAL`), đi qua `FactStore` → `InputRef` của Semantic Layer → `InputRef` của contract (B0, C và adapter A/B).
   - Chỉ xuất khi dữ liệu có mã; dữ liệu không có cột này cho đầu ra đúng hình dạng cũ. Validator không bắt buộc trường này; Bộ chấm không đọc `inputs`, nên điểm không đổi.
   - Không áp dụng ngược cho bản đóng băng GĐ3 (`b0-1.2.zip`, `c-1.0.zip`): log Test mù giữ nguyên, không có trường này.
