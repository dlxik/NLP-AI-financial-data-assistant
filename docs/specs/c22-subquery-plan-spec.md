# Đặc tả Kế hoạch Truy vấn Con & Phân rã Câu hỏi (`c-query-2.2`, Bản nháp v0.1 — TV3 GĐ4)

- **Phạm vi:** Tài liệu thiết kế bước N1–N2 giữa **TV3 (Lanh)** và **TV2 (Cúc)** theo [ke-hoach-cai-thien-gd4.md](../qa/ke-hoach-cai-thien-gd4.md), giữ nguyên hoàn toàn mã nguồn GĐ3 đã khóa (`c-query-1.0`, `b0-1.2`, `phase3_runner.py`).
- **Mục tiêu:** Thay vì buộc mô hình 3B vừa hiểu câu hỏi vừa viết biểu thức số học thô ngay trong một bước (`C2.1`), `C2.2` tách thành hai khối tường minh trong **cùng 1 lượt gọi LLM ở chế độ `first_pass`** (và tối đa 3 lượt ở `repair`, giữ công bằng ngân sách với `C2.1`):
  1. `decomposition`: phân rã ý định, mã cổ phiếu, kỳ báo cáo, phạm vi sở hữu (`parent` / `total` / `ambiguous`), đơn vị kỳ vọng và các câu hỏi con.
  2. `plan`: danh sách các bước (`steps`) có thứ tự phụ thuộc (`depends_on`, `operands`) cùng bước đầu ra (`output_step`), hoặc chuyển sang `clarify` / `unsupported`.

---

## 1. Cấu trúc JSON đầu ra chuẩn (`c-query-2.2`)

```json
{
  "decomposition": {
    "intent": "derived_metric",
    "tickers": ["AAA"],
    "periods": ["2024Q3"],
    "ownership_scope": "not_applicable",
    "expected_unit": "ratio",
    "sub_questions": [
      "Tra doanh thu thuần AAA quý 3/2024",
      "Tra lợi nhuận gộp AAA quý 3/2024",
      "Tính giá vốn = doanh thu thuần - lợi nhuận gộp",
      "Chia lợi nhuận gộp cho giá vốn"
    ],
    "ambiguity_reason": null,
    "clarify_candidates": []
  },
  "plan": {
    "kind": "plan",
    "steps": [
      {"step_id": "Q1", "op": "lookup", "metric": "net_revenue", "ticker": "AAA", "period": "2024Q3", "unit": "VND"},
      {"step_id": "Q2", "op": "lookup", "metric": "gross_profit", "ticker": "AAA", "period": "2024Q3", "unit": "VND"},
      {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "VND"},
      {"step_id": "Q4", "op": "divide", "operands": ["Q2", "Q3"], "depends_on": ["Q2", "Q3"], "unit": "ratio"}
    ],
    "output_step": "Q4",
    "output_ticker": "AAA",
    "output_period": "2024Q3",
    "output_metric": "formula",
    "output_unit": "ratio"
  }
}
```

### 1.1. Khối `decomposition`
| Trường | Kiểu | Giá trị hợp lệ | Ý nghĩa |
|---|---|---|---|
| `intent` | `string` | `lookup` \| `compare_change` \| `rank` \| `screen` \| `derived_metric` \| `clarify` \| `unsupported` | Phân loại ý định trước khi lập kế hoạch |
| `tickers` | `list[str]` | Danh sách mã VN30/giả lập (viết hoa) | Các mã được nhắc tường minh trong câu |
| `periods` | `list[str]` | Danh sách nhãn kỳ chuẩn | Các kỳ được nhắc trong câu |
| `ownership_scope` | `string` | `parent` \| `total` \| `not_applicable` \| `ambiguous` | Phạm vi cổ đông mẹ vs toàn tập đoàn |
| `expected_unit` | `string \| null` | `VND` \| `ratio` \| `pp` \| `times` \| `null` | Đơn vị đầu ra kỳ vọng |
| `sub_questions` | `list[str]` | Chuỗi mô tả từng bước con | Dấu vết phân rã bằng tiếng Việt |
| `ambiguity_reason` | `string \| null` | Mô tả ngắn nếu câu mơ hồ | Lý do cần hỏi lại |
| `clarify_candidates` | `list[str]` | Token từ vựng chuẩn (`CLARIFY_TOKENS`, mã chỉ số, nhãn kỳ) | Danh sách lựa chọn |

### 1.2. Khối `plan` và cấu trúc từng `step`
- **`plan.kind`:** `"plan"` | `"clarify"` | `"unsupported"`.
- Với `kind = "plan"`, mỗi phần tử trong `plan.steps` có các trường theo thỏa thuận mục 2 (`ke-hoach-cai-thien-gd4.md`):
  - `step_id`: định danh bước hợp lệ (`^[A-Za-z][A-Za-z0-9_]{0,15}$`, không trùng lặp).
  - `op`: thuộc 10 thao tác hợp lệ:
    - **Nhóm tra cứu Semantic Layer (dùng chung `c-query-1.0` + 2 khoản mục BS gốc):** `lookup`, `rank`, `screen`.
      - Ngoài 16 chỉ số chuẩn của Semantic Layer (`METRICS`), `c-query-2.2` hỗ trợ `op = "lookup"` trực tiếp từ `FactStore` cho 2 khoản mục bảng cân đối gốc: `equity_total` (`BS.EQUITY_TOTAL`) và `nci` (`BS.NCI`).
      - Riêng `lookup` trực tiếp `total_liabilities` (`BS.TOTAL_LIABILITIES`) của ngân hàng (không suy từ khoản mục khác, không kèm `change`) tra thẳng `FactStore` để trả `status = "missing_data"` kèm `missing_input` thay vì `not_applicable` khi thiếu dòng gốc.
    - **Nhóm ghép bước có thứ tự (chỉ nhận tham chiếu `step_id`, không nhận số thô):** `add`, `subtract`, `multiply`, `divide`, `avg`, `pct_change`, `diff_pp`.
  - `metric`, `ticker`, `tickers`, `universe`, `period`, `change`, `change_unit`, `cmp`, `threshold`, `order`, `top_n` (dùng cho `lookup`/`rank`/`screen`).
  - `operands`: danh sách có thứ tự đúng 2 `step_id` `[left, right]` (bắt buộc cho các phép không giao hoán `subtract`, `divide`, `pct_change`, `diff_pp`; nếu bỏ trống khi `depends_on` có đúng 2 bước thì lấy theo thứ tự `depends_on`).
    - Toán hạng viết gộp một lượt tra cứu (`lookup [total_assets, FY2023]`, `total_assets FY2023`) được tách thành bước `lookup` riêng khi có đúng một chỉ tiêu, một kỳ và xác định được một mã. Bước giống hệt đã có thì dùng lại. Thiếu thông tin thì vẫn báo lỗi. Toán hạng đã tách ghi ở `split_operands` trong trace.
  - `depends_on`: danh sách `step_id` phụ thuộc (tạo DAG không có chu trình).
  - `unit`: `"VND"` | `"ratio"` | `"pp"` | `"times"` | `null`.
- Với `kind = "clarify"`: bắt buộc có `metric` (thuộc 16 chỉ số danh mục), `candidates` (khác rỗng, thuộc `CLARIFY_TOKENS` / `METRICS` / nhãn kỳ), `reason`, và bảo toàn `tickers`, `period` đã biết từ câu hỏi.
- Với `kind = "unsupported"`: bắt buộc có `category` (thuộc `UNSUPPORTED_CATEGORIES`), `reason`, tùy chọn `metric`, `tickers`, `period`.

---

## 2. Quy ước kỳ, đơn vị và lan truyền lỗi

1. **Quy ước kỳ (`period` — khớp `semantic/labels.py`):**
   - Quý đơn lẻ (flow / ratio_window): `YYYYQn` (vd `2024Q3`).
   - Lũy kế trong năm: `3M<YYYY>`, `6M<YYYY>`, `9M<YYYY>`, `12M<YYYY>`, và cả năm `FY<YYYY>` (vd `FY2024`).
   - Chỉ số 4 quý trượt (`roe_ttm`, `roe_total`, `roa_ttm` hoặc flow TTM): `TTM@YYYY-MM-DD`.
   - Số dư & tỷ lệ số dư (`total_assets`, `total_liabilities`, `equity_total`, `equity_parent`, `liabilities_to_equity`): `YYYY-MM-DD` (cuối quý) hoặc `YYYYQn`/`FY<YYYY>` khi `c-query-1.0` quy đổi về cuối quý.
2. **Quy ước đơn vị (`unit`):**
   - Tiền tệ: `"VND"`. Tỷ lệ: `"ratio"` (thập phân `0.428571` = `42,86%`). Chênh lệch điểm phần trăm: `"pp"` (thang phân số `0.05` = `5` điểm %). Hệ số số dư: `"times"`.
   - Quy tắc kiểm tra đơn vị khi thực thi phép ghép:
     - `add`, `subtract`, `avg`, `pct_change`: yêu cầu hai toán hạng cùng đơn vị (`VND` với `VND`, `ratio` với `ratio`). Riêng `subtract` trên hai toán hạng `ratio` trả đơn vị `"pp"`.
     - `diff_pp`: yêu cầu hai toán hạng đều có đơn vị `"ratio"`, trả đơn vị `"pp"`.
     - `divide`: hai toán hạng cùng đơn vị → trả `"ratio"`, hoặc `"times"` nếu `step.unit == "times"` (hay `plan.output_unit == "times"` ở bước đầu ra); mẫu số là `"ratio"` hoặc `"times"` → trả đơn vị tử số; khác nữa → `metric_not_applicable`.
     - `multiply`: yêu cầu ít nhất một toán hạng là `"ratio"` hoặc `"times"`, trả đơn vị của toán hạng còn lại.
     - Bộ thực thi và verifier dùng chung hàm `schema.calc_unit`. Verifier suy đơn vị thật từ chỉ số và phép tính, không tin `unit` do mô hình khai.
   - Quy tắc mẫu số (trả `status = "not_meaningful"`, không có số):
     - `divide` có mẫu `== 0`, hoặc mẫu là VND với trị tuyệt đối dưới `RuleConfig.near_zero_abs_vnd` (1 tỷ) → `denominator_near_zero`.
     - `divide` có mẫu là số dư vốn chủ (`equity_total`, `equity_parent`, `equity_total − nci`, hoặc tổng/bình quân các số đó) và có điểm nào `<= 0` → `negative_equity`.
     - `pct_change` có gốc `<= 0` → `non_positive_base`; gốc VND dương dưới ngưỡng → `denominator_near_zero`.
     - Mẫu số âm khác, ví dụ mức giảm tài sản, vẫn hợp lệ.
3. **Phân biệt `missing_data` với `unsupported` và lan truyền lỗi:**
   - Nếu bất kỳ bước tra cứu lá (`Q1`, `Q2`, ...) trả `missing_data` / `not_meaningful` / `needs_clarification` / `not_applicable`, bước phụ thuộc dừng tính toán số, ghi nhận **`first_error_step`** và truyền nguyên trạng thái (`missing_data` ≠ `not_applicable`) kèm cảnh báo định vị lên đầu ra cuối.
   - `unsupported` chỉ dùng khi câu hỏi vượt ngoài ngôn ngữ phép toán của `c-query-2.2`, không dùng để thay cho dữ liệu bị thiếu.

4. **Mã chỉ tiêu của kết quả nhiều bước:** bộ thực thi suy mã theo thứ tự sau.
   - Công thức dựng từ ô nguồn khớp đúng định nghĩa danh mục và đúng kỳ thì ghi mã danh mục: `roe_ttm`, `roe_total`, `roa_ttm` (mẫu số bình quân cuối kỳ và cùng kỳ năm trước), `gross_margin`, `net_margin`, `liabilities_to_equity`.
   - Không khớp thì dùng `output_metric` do mô hình khai. Mô hình không khai thì ghi `formula`.

---

## 3. Bộ kiểm tra trước thực thi (`verifier.py`) & Dấu vết chẩn đoán (`c22_trace`)

Trước khi chạy bộ thực thi, lớp kiểm tra đối chiếu kế hoạch với câu hỏi gốc:
1. **`ownership_scope_conflict`:** Câu hỏi nhắc `ROE` kèm đồng thời tín hiệu cổ đông mẹ và toàn tập đoàn → bắt buộc `kind = "clarify"` với `{"roe_ttm", "roe_total"}` hoặc `"roe_basis"`; **ngoại trừ** câu yêu cầu rõ ràng **cả hai phạm vi** để so sánh/chia (`muon ca hai pham vi`, `ca hai pham vi`, `gap may lan`, `gap bao nhieu lan`).
2. **`unknown_ticker` / `ticker_not_in_question`:** Mã trong bước tra cứu phải nằm trong kho dữ liệu và khớp mã nêu trong câu hỏi (nếu câu nêu tường minh mã).
3. **`period_not_in_question` & `quarter_vs_ytd_mismatch`:** Kiểm năm nhắc trong câu hỏi (cho phép năm `t-1` nếu có tín hiệu so sánh `YoY`/`bình quân`/`đầu cuối`/`từ đầu đến cuối`/`biến động`, và `t-2` khi có tín hiệu gia tốc tăng trưởng như `cao hơn mức tăng trưởng`/`mỗi năm so với năm liền trước`), chặn nhầm `riêng quý N` với `9M/6M/3M` hoặc `lũy kế` với `YYYYQn`.
4. **`subtraction_direction_mismatch` & `division_direction_mismatch`:** So thứ tự `operands = [left, right]` với cấu trúc câu (`<A> trừ <B>`, `<P1> so với <P0>`, `<A> chiếm bao nhiêu phần trăm <B>`, `<A> chia cho <B>`, kể cả khái niệm phái sinh `giá vốn = doanh thu thuần − lợi nhuận gộp`).
   - **Tỷ trọng:** "tỷ trọng X trong Y" và "X chiếm bao nhiêu phần trăm Y" đều là X / Y. Chia ngược câu "tỷ trọng X trong Y" báo `share_ratio_direction_mismatch` (chặn hẳn); các cách nói khác báo `division_direction_mismatch` (nhắc một lần). Tỷ trọng gộp nhiều kỳ là tổng tử số / tổng mẫu số; lấy trung bình các tỷ trọng thì báo `pooled_ratio_mismatch`.
   - **Hai ROE (`roe_scope_order_mismatch`):** ROE được nêu là mốc ("so với ROE A", "coi ROE A là một lần", "ROE A làm mẫu số") là mẫu số dù đứng trước hay sau. "ROE A gấp mấy lần / chia cho ROE B" và "tỷ số giữa ROE A và ROE B" lấy A làm tử số. Chỉ liệt kê hai ROE thì không kết luận thứ tự.
   - **Kỳ (theo T6):** nhầm quý đơn lẻ với lũy kế báo `quarter_vs_ytd_mismatch`; đúng loại nhưng sai quý hoặc sai số tháng báo `flow_window_mismatch`. "9 tháng", "cộng dồn 9 tháng", "lũy kế đến quý 3" cần `9M`; "cả năm" cần `FY`; "quý 3" cần `YYYYQ3`. Chỉ xét chỉ tiêu theo thời kỳ, không xét số dư. Bỏ qua khi kế hoạch cộng/trừ nhiều kỳ trong cùng năm để suy kỳ cần hỏi, hoặc khi câu nêu kỳ chưa đọc chắc được.
5. **`unit_mismatch`:** Câu hỏi `điểm phần trăm` / `điểm %` không được dùng `pct_change` hay trả đơn vị `ratio`; câu hỏi `gấp/bằng mấy lần` / `gấp/bằng bao nhiêu lần` yêu cầu đơn vị đầu ra `"times"`; hai toán hạng cộng/trừ phải tương thích đơn vị; `output_unit` khai khác đơn vị tính ra thì báo lỗi, trừ khi kết quả đã đúng đơn vị câu hỏi yêu cầu.
6. **`clarify_missing_context`:** Khi `kind = "clarify"`, bắt buộc giữ `ticker` và `period` nếu câu hỏi đã nêu rõ.

Khi phát hiện lỗi ở `json_parse`, `plan_parse` hoặc `verifier`, chế độ `repair` gửi lại đúng thông báo lỗi và bước vi phạm cho LLM trong giới hạn ngân sách đã chốt. Mỗi lượt chạy lưu `details["c22_trace"]` gồm: `steps` (trạng thái, giá trị, đơn vị, mã và kỳ của chính bước đó, danh sách ô nguồn `inputs`), `first_error_step`, `decomposition`, và `attempts`.
