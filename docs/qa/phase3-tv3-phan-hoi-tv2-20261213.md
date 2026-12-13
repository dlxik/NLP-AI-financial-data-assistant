# Phản hồi của TV3 (Lanh) gửi TV2 (Cúc) về đối chiếu Contract, nhãn adapter A/B & quy ước chấm GĐ3 (13/12/2026)

- **Người gửi:** Lanh (TV3 — Output Contract & Pipeline A/B)
- **Người nhận:** Cúc (TV2 — Semantic Layer, B0 & Phương pháp C)
- **Phạm vi:** Phản hồi đầy đủ các xác nhận của TV2 về `UNRESOLVED_METRIC`, `ok/table`, `labels.py`, 56 tên `metric` chuẩn, 5 dạng lệch nhãn adapter của Phương pháp B, thang đo `pp`, `bank_interest_income`, và đầu vào Demo truy vết M5 (GĐ4). Toàn bộ kiểm tra thực hiện trên mã đóng băng bằng fixture giả lập; không sửa mã đóng băng (`src/`, `configs/`, `scripts/`) và không đụng dữ liệu Test.

---

## Phần 1. Kết quả kiểm tra và thống nhất phía TV3 (Lanh)

### 1.1. Rà soát Phương pháp A trên 5 dạng lệch nhãn adapter giữa B và B0/C

TV3 đã rà đường xuất của **Phương pháp A** (`METHOD_A_SYSTEM_PROMPT` trong [methods.py:L49-L93](../../src/fin_assistant/pipelines/methods.py#L49-L93), schema bảng wide trong [wide_table.py:L61-L100](../../src/fin_assistant/pipelines/wide_table.py#L61-L100), và nhánh passthrough tại `_normalize_semantic_payload` ở [methods.py:L204](../../src/fin_assistant/pipelines/methods.py#L204)) đối chiếu với **B** và **B0/C** (`semantic/labels.py`):

| Dạng câu hỏi | B0 / C xuất (`labels.py`) | B xuất (`_normalize_semantic_payload`) | A (`wide_table.py` + `METHOD_A_SYSTEM_PROMPT`) |
|---|---|---|---|
| **1. Chênh lệch tiền YoY** | `net_revenue_delta @ 2024Q4` | `net_revenue_yoy_delta @ 2024Q4` | Tên `metric` do model tự đặt; nhãn kỳ lấy từ cột `period` của bảng wide (`2024Q4` / `FY2024`) |
| **2. Flow 4 quý (TTM)** | `net_revenue @ TTM@2024-12-31` | `net_revenue_ttm @ 2024Q4` | Prompt A chỉ minh họa `roe_ttm @ TTM@2024-12-31`; với các chỉ số flow 4 quý khác, bảng wide không dùng nhãn `TTM@...` |
| **3. Biên cả năm, điểm %** | `gross_margin_yoy_pp @ FY2024` | `gross_margin_ytd_yoy_pp @ FY2024` | Khớp B0/C nếu model đi theo Ví dụ 4 trong prompt A (`net_margin_yoy_pp @ FY2024`, [methods.py:L84-L86](../../src/fin_assistant/pipelines/methods.py#L84-L86)) |
| **4. Số dư (`stock`)** | `total_assets @ 2024-12-31` | `total_assets @ 2024Q4` | Bảng wide `df` giữ kỳ `2024Q4` / `FY2024` ([wide_table.py:L71-L72](../../src/fin_assistant/pipelines/wide_table.py#L71-L72)) và đi passthrough qua `methods.py:L204` |
| **5. Tỷ lệ số dư (`ratio_stock`)** | `liabilities_to_equity @ 2024-12-31` | `liabilities_to_equity @ 2024Q4` | Bảng wide `df` giữ kỳ `2024Q4` / `FY2024`; prompt A không ép quy đổi kỳ sang `YYYY-MM-DD` |

**Kết luận đối với Phương pháp A:**
- **Phương pháp A có rủi ro lệch nhãn ở cả 5 dạng (không chỉ dạng 4 và 5):** kết quả của A đã có sẵn `answer_type`, nên đi thẳng qua `_normalize_semantic_payload` ([methods.py:L204](../../src/fin_assistant/pipelines/methods.py#L204)) mà không qua `normalize_period_label` hay `normalize_metric_for_eval`. Hệ quả: Dạng 1 tên `metric` do model tự đặt; Dạng 2 bảng wide không có nhãn `TTM@...` cho chỉ số flow; Dạng 3 chỉ khớp khi model làm theo Ví dụ 4 (không có gì bảo đảm bắt buộc); Dạng 4–5 giữ nguyên nhãn kỳ `2024Q4` / `FY2024` của bảng wide.
- Do đó cần nhờ **Linh đếm thêm phía A trên cả 5 dạng** cùng với B (chỉ lấy số đếm lượt đúng giá trị nhưng lệch nhãn).

### 1.2. Cảnh báo về thang đo `pp` / `percentage_point`
- Kiểm tra mã đóng băng cho thấy cả **B0, C, B** ([semantic/metrics.py:L442](../../src/fin_assistant/semantic/metrics.py#L442)) lẫn **A** ([methods.py:L84-L86](../../src/fin_assistant/pipelines/methods.py#L84-L86): `m24 - m23`, `unit='pp'`; [wide_table.py:L87](../../src/fin_assistant/pipelines/wide_table.py#L87)) đều xuất đơn vị `pp` theo **thang phân số** (ví dụ `0.05` = 5 điểm %, `-0.00167` = −0,167 điểm %).
- Trong khi đó, một số ca Dev như `D204` ([benchmark/dev/phase2/cases.json:L111-L113](../../benchmark/dev/phase2/cases.json#L111-L113)) từng lưu `unit = "percentage_point"` ở **thang ×100** (`value = 5`).
- Do đó TV3 đã bổ sung vào Quy tắc 3 của bản đề xuất quy ước chấm điều kiện rõ ràng: **TV5 (Linh) kiểm tra thang đo thực tế trong `keeper/gold.json`** — nếu Gold gốc lưu ở thang ×100 thì `convert_keeper_gold` đổi `percentage_point -> pp` đồng thời chia cả `value` lẫn `abs_tol` cho `100` (nếu đã ở thang phân số thì giữ nguyên giá trị). Đây là **phép đổi Gold tất định, khai báo trước khi chấm, không thuộc phân tích độ nhạy (b)**.

### 1.3. Đính chính `output-contract.md` mục 5.4 (`bank_interest_income` — phân tách cả hai đường đi)
- Hiện có hai đường đi khác nhau trong mã nguồn:
  - **GĐ3:** `phase3_runner.py:178` gọi `answer_contract` → đi qua `semantic/labels.py:32-35` (`candidate_token`), giữ nguyên `bank_interest_income` (chỉ ánh xạ `bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income`); nhánh B (`_normalize_semantic_payload`) không ánh xạ `candidates`, chỉ chuyển thẳng.
  - **Adapter pilot GĐ1 cũ:** `adapters.py:21-25` (`TV2_TO_EVAL_CANDIDATES`) qua `b0_answer_to_pipeline_output` chỉ dùng ở `scripts/run_pilot_integration.py` vẫn đổi sang `interest_income`, không dùng ở GĐ3.
- TV3 đã sửa [docs/specs/output-contract.md:L131](../specs/output-contract.md#L131) ghi rõ cả hai đường đi mà không sửa mã đóng băng.

### 1.4. Đồng thuận quy ước chấm `Scorer Policy v1.2`
TV3 đã cập nhật [phase3-tv3-scoring-policy-proposal-20261213.md](./phase3-tv3-scoring-policy-proposal-20261213.md) đồng bộ với toàn bộ đề nghị của TV2:
1. **`UNRESOLVED_METRIC = "unresolved"` (`b0/output.py:L47`):** nhất trí giữ chủ ý của bản khóa — câu trả `"unresolved"` **không bao giờ** được tính đúng hành vi (`behavior_correct = False`), kể cả khi Gold là `not_applicable` hay khi `GoldCase.metric is None`.
2. **Danh mục 56 tên `metric` chuẩn (`labels.py`):** nhất trí giữ so khớp chuỗi chính xác trong 56 tên chuẩn với các họ thuộc danh mục (họ `needs_clarification` dùng tên gốc; không có `_yoy_delta`, `_ytd...`, `_ttm`); chỉ dùng `GoldCase.metric = None` (kèm kiểm tra khác rỗng và `!= "unresolved"`) cho họ ngoài 56 tên chuẩn nếu có.
3. **Phương án `(a)` & `(b)` cho 5 dạng lệch nhãn adapter:**
   - **(a) Kết quả chính:** giữ chấm **khớp chính xác** theo đúng quy ước đã đăng ký trước.
   - **(b) Phân tích độ nhạy có điều kiện:** nhờ TV5 (Linh) đếm (chỉ lấy số đếm) xem có bao nhiêu câu Gold thuộc 5 dạng trên và bao nhiêu lượt **B hoặc A** đúng giá trị nhưng lệch nhãn. Nếu `> 0`, chạy thêm bảng phân tích độ nhạy cơ học trên raw log cũ cho **cả 4 phương pháp** chỉ riêng 5 dạng đó (ghi rõ là hậu kiểm sau khi đã có dự đoán, không chạy lại Test); nếu cả hai bằng `0` thì bỏ qua `(b)`.
4. **6 điểm kiểm Gold Có/Không gửi TV5 (Linh):** đã ghi đầy đủ trong Mục 3 của [phase3-tv3-scoring-policy-proposal-20261213.md](./phase3-tv3-scoring-policy-proposal-20261213.md) gồm: (1) 56 tên `metric` chuẩn, (2) `metric` các họ `needs_clarification`, (3) thang đo `pp`, (4) kỳ số dư `YYYY-MM-DD` & `TTM@YYYY-MM-DD`, (5) ứng viên ngân hàng giữ nguyên `bank_interest_income`, (6) cảnh báo `override`.

### 1.5. Đầu vào cho Demo truy vết M5 (GĐ4)
- Đã ghi nhận hướng dẫn của Cúc: dùng trực tiếp `answer_contract(B0System(store), ...)` cho B0 và `run_offline(store, ...)` / `MethodC.run_question(...)` cho C từ bản khóa để lấy đủ `PipelineOutput` (`interpreted_query`, `details.interpretation`, `value`/`period`, `formula`, `warnings`, `inputs`/`source_ref`) tích hợp vào giao diện Demo GĐ4.

---

## Phần 2. Kết quả kiểm chứng tự động & phạm vi cập nhật

### 2.1. Kiểm chứng bằng fixture giả lập
- Tạo mới tệp test giả lập [test_phase3_label_parity_audit.py](../../tests/pipelines/test_phase3_label_parity_audit.py) gồm **7 ca kiểm thử** (`test_b_vs_b0c_five_label_divergences` [5 ca], `test_method_a_passthrough_behavior_on_five_cases`, `test_bank_candidate_tokens_match_frozen_labels`), chứng minh đúng cả 5 dạng lệch của B, hành vi passthrough + thang `pp` phân số của A và quy tắc `candidate_token`.
- Lệnh đã chạy:
  ```powershell
  python -m pytest -v tests/pipelines/test_phase3_label_parity_audit.py tests/pipelines/test_phase3_contract_review_synthetic.py tests/evaluation/test_phase3_gold_adapter.py tests/evaluation/test_phase3_scoring.py tests/evaluation/test_phase3_diagnostics.py
  ```
- Kết quả quan sát được: **`25 passed, 1 warning in 3.34s`** (gồm 7 test mới và 18 test đối chiếu hợp đồng/chấm hiện hành; 1 warning `PytestRemovedIn10Warning` từ plugin `anyio`).

### 2.2. Phạm vi tệp thay đổi (không chạm mã đóng băng)
- Không có bất kỳ chỉnh sửa nào dưới `src/`, `configs/`, hoặc `scripts/`.
- Các tệp chỉ thuộc phạm vi tài liệu QA/đặc tả và test giả lập của TV3 (được commit & push lên cả `main` và `lanh`, không nằm trong `runs/`):
  - Sửa: [docs/specs/output-contract.md](../specs/output-contract.md) (ghi rõ cả hai đường đi GĐ3 & pilot GĐ1 ở dòng 131 mục 5.4).
  - Sửa: [docs/qa/phase3-tv3-scoring-policy-proposal-20261213.md](./phase3-tv3-scoring-policy-proposal-20261213.md) (đồng bộ đề xuất `v1.2`, rà Phương pháp A trên cả 5 dạng, điều kiện chia 100 cho thang `pp`, phương án `(a)/(b)` và 6 điểm kiểm gửi TV5).
  - Thêm mới: [docs/qa/phase3-tv3-phan-hoi-tv2-20261213.md](./phase3-tv3-phan-hoi-tv2-20261213.md) (tài liệu phản hồi này).
  - Thêm mới: [tests/pipelines/test_phase3_label_parity_audit.py](../../tests/pipelines/test_phase3_label_parity_audit.py) (7 ca test giả lập).
