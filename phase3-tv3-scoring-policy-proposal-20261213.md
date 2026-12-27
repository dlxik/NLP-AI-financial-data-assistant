# Đề xuất chốt Quy ước chấm GĐ3 (Scorer Policy v1.2) — TV3 (Lanh)

- **Ngày lập:** 13/12/2026
- **Vai trò:** TV3 (Lanh — phụ trách Output Contract & Pipeline A/B)
- **Cơ sở đối chiếu:** [phase3-tv3-contract-review-20261213.md](./phase3-tv3-contract-review-20261213.md) (commit `e9db640`), [phase3-tv4-handoff-20261213.md](./phase3-tv4-handoff-20261213.md) (commit `05ca35b`), Output Contract v0.1 ([output-contract.md](../specs/output-contract.md)), và mã nguồn TV5 hiện hành trên `main` ([models.py](../../src/fin_assistant/evaluation/models.py), [scorer.py](../../src/fin_assistant/evaluation/scorer.py), [phase3_gold.py](../../src/fin_assistant/evaluation/phase3_gold.py), [score_phase3.py](../../scripts/score_phase3.py)).
- **Nguyên tắc phân tách trách nhiệm:** TV3 không tự ý chỉnh sửa mã nguồn bộ chấm của TV5 (`src/fin_assistant/evaluation/`). Văn bản này chốt rõ 6 quy tắc đề xuất từ phía TV3 để **TV5 (Linh)**, **TV4 (Hiền)** và **TV2 (Cúc)** rà soát và ký duyệt; sau khi 4 bên thống nhất, TV5 phát hành phiên bản chấm `v1.2` và chấm lại trực tiếp trên raw log đã niêm phong.

---

## 1. Các bất biến giữ nguyên (Không thay đổi so với giao thức đã khóa)

1. **Giữ nguyên phiên Test mù & gói session đã thu:** `tv4-tv5-experiment-001.zip` (SHA-256 `d3ea5d4a43157a7ba5143beb410cf78880f09eb95a83e7d34504eae0622fd61a`), không sửa mã đóng băng `00e905f`, không chạy lại bất kỳ lượt gọi LLM nào.
2. **Giữ nguyên bản đóng băng B0/C đã kiểm chứng trong container gốc:** `b0-1.2.zip` (SHA-256 `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`) và `c-1.0.zip` (SHA-256 `437fb8c1544681aac3bec3e326594747fa07f37fee2b67b869a46630f7b2eb6b`), đã đạt `freeze_tv2.py --check` trong container `hien-phase3-blind-1212`.
3. **Không sửa dữ liệu gốc niêm phong:** không sửa `keeper/questions.json` hay `keeper/gold.json` bên trong gói Test/Gold v2.
4. **Giữ nguyên mẫu số `N`:** mọi lượt có lỗi thực thi (`error_type != null`) hoặc thiếu dự đoán đều giữ nguyên trong mẫu số `N` với `answered = False`, `behavior_correct = False`.
5. **Tách chế độ và phương pháp thống kê:** báo cáo tách riêng `first_pass` và `repair` cho A, B, C; không gộp 3 seed thành mẫu lớn để chạy McNemar mà chỉ dùng Bootstrap theo họ câu.

---

## 2. 6 Quy tắc chốt đề xuất cho Scorer Policy v1.2

### Quy tắc 1: So khớp `metric` (56 tên chuẩn B0/C vs họ ghép ngoài danh mục & `"unresolved"`)

TV4 đề nghị ngoại lệ cho trường hợp `needs_clarification` do xung đột cơ sở ROE. Trường hợp này dùng metric Gold null và quy tắc candidates riêng, chờ các bên duyệt theo [phiếu TV4 ngày 14/12](tv4-de-xuat-ky-v12.md).
- **Quy tắc chốt:**
  - Đối với các họ thuộc danh mục chuẩn của bản khóa (tập **56 tên** sinh bởi `labels.py`: 16 tên gốc + 10 tên VND kèm `_yoy`/`_qoq`/`_delta` + 5 tỷ lệ kèm `_yoy_pp`/`_qoq_pp`; mọi họ có Gold là `needs_clarification` dùng tên gốc; không có hậu tố `_yoy_delta`, `_ytd...`, `_ttm`): giữ nguyên so khớp chuỗi chính xác `prediction.get("metric") == gold.metric`.
  - Đối với họ ghép ngoài 56 tên chuẩn (nếu có): đặt `GoldCase.metric = None` (trong tệp `mapping_v1.2.json` ghi giá trị `null` kèm `reviewed_by` đủ 4 bên). Khi `gold.metric is None`, bộ chấm chỉ kiểm tra điều kiện hợp lệ Output Contract **và loại trừ `"unresolved"`**: `isinstance(m, str) and bool(m.strip()) and m != "unresolved"`; nếu vi phạm thì báo `"metric missing"` hoặc `"metric unresolved"`.
  - **Đồng thuận với TV2 (Cúc) về `UNRESOLVED_METRIC = "unresolved"`:** khi B0/C không xác định được chỉ số trong danh mục (`b0/output.py:L47`), giá trị `"unresolved"` **không bao giờ** được tính đúng hành vi (`behavior_correct = False`), kể cả khi Gold là `not_applicable`.
- **Căn cứ hợp đồng:** [contract.py:L602-L605](../../src/fin_assistant/pipelines/contract.py#L602-L605), [b0/output.py:L47,L57,L116](../../src/fin_assistant/b0/output.py#L47-L57), [semantic/labels.py:L38-L48](../../src/fin_assistant/semantic/labels.py#L38-L48), [method_c/executor.py:L40-L45](../../src/fin_assistant/method_c/executor.py#L40-L45).
- **Tác động dự kiến:** Bảo toàn đúng nguyên tắc chấm theo 56 tên chuẩn với các họ trong danh mục (xử lý `SYN_C01`, `SYN_C02`), đồng thời giữ đúng chủ ý phạt câu trả `"unresolved"`.

### Quy tắc 2: Kiểm tra `answer_type` (`single` / `table` / `action`)
- **Quy tắc chốt:**
  - Khi `gold.status == "ok"`: giữ so khớp chặt `prediction.get("answer_type") == gold.answer_type`. TV5 & TV4 rà lại các câu trong Gold niêm phong có bản chất trả bảng nhiều mã/lọc hợp lệ (`ok/table`) để khai báo `answer_type = "table"` và `rows` trong `overrides` (không thay đổi giá trị gốc).
  - Khi `gold.status == "empty_valid"`: bắt buộc `answer_type == "table"` và `rows == []`.
  - Khi `gold.status in {"needs_clarification", "not_applicable"}`: bắt buộc `answer_type == "action"`.
  - Khi `gold.status in {"missing_data", "not_meaningful"}`: chấp nhận `answer_type == "action"`, và **chấp nhận thêm `answer_type == "table"`** với điều kiện `prediction.get("value") is None`.
- **Căn cứ hợp đồng:** [output-contract.md:L89-L94](../specs/output-contract.md#L89-L94), [b0/output.py:L158](../../src/fin_assistant/b0/output.py#L158), `PipelineOutput.from_multi_dict` ([contract.py:L504](../../src/fin_assistant/pipelines/contract.py#L504)) và `validate_output_contract` ([contract.py:L657-L666](../../src/fin_assistant/pipelines/contract.py#L657-L666)) vốn đặt và chấp nhận `answer_type = "table"` cho `MultiResult` mang trạng thái `missing_data`/`not_meaningful`.
- **Tác động dự kiến:** Xử lý dứt điểm độ lệch `Lệch answer_type > Lệch status` đã quan sát ở B0 và B trên các câu bảng/hành động (xử lý `SYN_C03`, `SYN_C04`).

### Quy tắc 3: Chuẩn hóa `unit`, `value`, `abs_tol` & thang đo `pp` khi chuyển Gold
- **Quy tắc chốt:** Đồng bộ `convert_keeper_gold` ([phase3_gold.py:L56-L59](../../src/fin_assistant/evaluation/phase3_gold.py#L56-L59)) với chuẩn đầu ra của cả 4 hệ thống:
  - Nếu nguồn ghi `unit == "pct"`: đổi thành `unit = "ratio"`, chia `value` và `abs_tol` cho `100` (giữ nguyên `rel_tol`).
  - **Cảnh báo thang đo `pp` / `percentage_point`:** Cả **B0, C, B** ([semantic/metrics.py:L442](../../src/fin_assistant/semantic/metrics.py#L442)) lẫn **A** ([methods.py:L84-L86](../../src/fin_assistant/pipelines/methods.py#L84-L86), [wide_table.py:L87](../../src/fin_assistant/pipelines/wide_table.py#L87)) đều xuất `pp` theo **thang phân số** (ví dụ `0.05` = 5 điểm %, `-0.00167` = −0,167 điểm %), trong khi Dev Gold `D204` ([cases.json:L111-L113](../../benchmark/dev/phase2/cases.json#L111-L113)) từng lưu `percentage_point` ở **thang ×100** (`5.0`). TV5 kiểm tra thang đo thực tế của `percentage_point`/`pp` trong `keeper/gold.json` (Có/Không):
    - Nếu Gold niêm phong lưu ở thang ×100: đổi `unit = "pp"` **và chia `value`, `abs_tol` cho `100`**.
    - Nếu Gold niêm phong đã lưu ở thang phân số: đổi `unit = "pp"` và giữ nguyên `value`, `abs_tol`, `rel_tol`.
  - Giữ nguyên `VND`, `ratio` và `times` khi Gold đã cùng thang với contract. Với cả hai nhãn nguồn `pp` và `percentage_point`, dùng thang của công thức Gold để chọn phép đổi bên trên. Giữ nguyên `rel_tol` vì đây là sai số tương đối.

  **Ý kiến TV4 ngày 14/12/2026.** Hiền đồng ý quy đổi một lần ở tầng chuyển Gold sau khi bốn bên duyệt. Fixture Dev D204 cho 5 điểm phần trăm từ 0,25 trừ 0,20. Giá trị kỳ vọng theo contract là 0,05 với đơn vị `pp`. Fixture bổ sung cần bao phủ số âm, sai số tuyệt đối và trường hợp đầu vào đã ở thang phân số. Với ứng viên ngân hàng ở GĐ3, giữ nguyên `bank_interest_income`. TV5 báo cả hai số đếm của điều kiện (b) bằng 0, do đó bỏ bảng độ nhạy (b).
- **Căn cứ hợp đồng:** [output-contract.md:L121-L123](../specs/output-contract.md#L121-L123), [export-dev.mjs:L49-L53](../../benchmark/phase2/export-dev.mjs#L49-L53), [semantic/metrics.py:L440-L442](../../src/fin_assistant/semantic/metrics.py#L440-L442), [methods.py:L84-L86](../../src/fin_assistant/pipelines/methods.py#L84-L86). Phép đổi thực hiện tất định trong `convert_keeper_gold`, tuyệt đối không sửa `keeper/gold.json`. **Đây là phép đổi Gold tất định, khai báo trước khi chấm, không thuộc phân tích độ nhạy (b).**
- **Tác động dự kiến:** Tránh lỗi kép vừa `unit mismatch` vừa `value outside tolerance` hoặc lệch hệ số 100x ở các câu điểm phần trăm (xử lý `SYN_C06`).

### Quy tắc 4: Chuẩn hóa `period` & bảo toàn cặp đối lập kỳ
- **Quy tắc chốt:**
  - `convert_keeper_gold` sử dụng `overrides` (trường `period` không thuộc `forbidden` ở [phase3_gold.py:L65](../../src/fin_assistant/evaluation/phase3_gold.py#L65)) để chuẩn hóa nhãn kỳ kỳ vọng theo đúng loại chỉ số/họ theo [output-contract.md:L124-L127](../specs/output-contract.md#L124-L127) và [export-dev.mjs:L36-L37](../../benchmark/phase2/export-dev.mjs#L36-L37):
    - Chỉ số dòng tiền / KQKD lũy kế năm: `FY<YYYY>`; lũy kế 9 tháng: `9M<YYYY>`; quý đơn lẻ: `YYYYQn`.
    - Chỉ số TTM: `TTM@<YYYY>-MM-DD` (ví dụ `FY2024` → `TTM@2024-12-31`).
    - Chỉ số số dư bảng cân đối tại cuối kỳ: `<YYYY>-MM-DD` (ví dụ `FY2024` → `2024-12-31`).
  - **Ràng buộc chống nới lỏng sai kỳ:** Tuyệt đối không đồng nhất quý đơn lẻ với lũy kế (`2024Q4` ≠ `FY2024`, `2024Q3` ≠ `9M2024`) và không suy nhãn kỳ từ đầu ra của model. Nếu cần nhận diện biến thể định dạng thuần hình thức (như `Q4/2024` ↔ `2024Q4`), chỉ áp dụng theo quy tắc cố định được duyệt trước.
- **Căn cứ hợp đồng:** Quy chuẩn kỳ ngữ nghĩa trong [output-contract.md:L124-L127](../specs/output-contract.md#L124-L127) và bộ chuyển Dev [export-dev.mjs:L36-L37](../../benchmark/phase2/export-dev.mjs#L36-L37).
- **Tác động dự kiến:** Loại bỏ lỗi `period mismatch` giả tạo trên các câu hỏi TTM/cân đối mà vẫn giữ nguyên khả năng bắt lỗi nhầm quý vs lũy kế trên cặp đối lập (xử lý `SYN_C05`).

### Quy tắc 5: `required_warning_codes` & `required_candidates`
- **Quy tắc chốt:**
  - Khi bản ghi nguồn trong Gold niêm phong có `required_warning` (tương tự [export-dev.mjs:L57](../../benchmark/phase2/export-dev.mjs#L57)), `convert_keeper_gold` ánh xạ sang `required_warning_codes` theo bảng đổi mã đã chốt ở [output-contract.md:L129-L131](../specs/output-contract.md#L129-L131) (`BANK_REVENUE_UNDEFINED` → `bank_no_net_revenue`, `MISSING_OPENING_EQUITY` → `missing_input`), thay vì gán cứng danh sách rỗng `[]`.
  - TV5 đối chiếu từ vựng `candidates` theo [output-contract.md:L131](../specs/output-contract.md#L131): ở **GĐ3** (`phase3_runner.py:178` → `answer_contract` → `labels.candidate_token`, nhánh A/B ở `_normalize_semantic_payload` chuyển thẳng `candidates`), chỉ ánh xạ `bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income` và **`bank_interest_income` giữ nguyên** (adapter pilot GĐ1 ở `adapters.py:21-25` không dùng ở GĐ3); điền `overrides` nếu cần và giữ nguyên quy tắc định vị cảnh báo (`ticker` / `period` / `item_code`) của `evaluation/warnings.py`.
- **Căn cứ hợp đồng:** [output-contract.md:L113-L114,L129-L131](../specs/output-contract.md#L113-L131), [phase3_gold.py:L61-L62](../../src/fin_assistant/evaluation/phase3_gold.py#L61-L62).
- **Tác động dự kiến:** Bảo đảm các câu kiểm tra cảnh báo/làm rõ được chấm đúng theo chuẩn `Silent-wrong` của kế hoạch.

### Quy tắc 6: Hồ sơ kiểm toán song song & chỉ số phụ `c_outcome`
- **Quy tắc chốt:**
  - TV5 giữ nguyên bản chấm nháp `v1.1` (bản ghi nhận `0/372` do `metric mismatch`) làm hồ sơ đối chứng lịch sử, đồng thời xuất bản chấm chính thức `v1.2`, kết quả Bootstrap theo họ câu và cặp đối lập từ chính `collected.jsonl` đã niêm phong (ghi tệp mới, không ghi đè `v1.1`).
  - Báo cáo `v1.2` ghi đầy đủ SHA-256 của: `plan`, `collected`, `handoff`, `seal`, `sealed_gold`, `scorer_gold_v1.2`, `mapping_v1.2`, `pairs`, `contrast_pairs`, kèm phiên bản `scorer_version = "1.2"`.
  - Bổ sung bảng đếm trường `output.details.c_outcome` (`expressed` / `clarify` / `unsupported:<category>`) của C `repair` vào báo cáo tổng hợp theo đề nghị của TV2 (Cúc) — trường này đã được kiểm chứng giữ nguyên qua [phase3_runner.py:L75-L80](../../src/fin_assistant/pipelines/phase3_runner.py#L75-L80) và [contract.py:L417](../../src/fin_assistant/pipelines/contract.py#L417).
- **Căn cứ hợp đồng:** [score_phase3.py:L57-L110](../../scripts/score_phase3.py#L57-L110), [method_c/pipeline.py:L7-L13,L144](../../src/fin_assistant/method_c/pipeline.py#L7-L13).
- **Tác động dự kiến:** Giữ chuỗi kiểm toán minh bạch 100% và đo tách bạch khả năng biểu đạt của Phương pháp C theo mục 6.2 đề cương.

---

## 3. Đối chiếu 5 dạng lệch nhãn adapter A/B vs B0/C & đề xuất phân tích độ nhạy

Sau khi TV2 (Cúc) chỉ ra 5 dạng lệch nhãn giữa đường xuất của **B** (`_normalize_semantic_payload` trong [methods.py:L127-L204](../../src/fin_assistant/pipelines/methods.py#L127-L204)) với đường xuất của **B0/C** (`semantic/labels.py`), TV3 đã rà soát thêm phía **Phương pháp A** và kiểm chứng toàn bộ bằng fixture tổng hợp trong [test_phase3_label_parity_audit.py](../../tests/pipelines/test_phase3_label_parity_audit.py):

| Dạng câu hỏi | B0 / C xuất (`labels.py`) | B xuất (`_normalize_semantic_payload`) | A (`wide_table.py` + `METHOD_A_SYSTEM_PROMPT`) |
|---|---|---|---|
| **1. Chênh lệch tiền YoY** | `net_revenue_delta @ 2024Q4` | `net_revenue_yoy_delta @ 2024Q4` | Tên cột/nhãn tự đặt từ bảng wide `df` (nhãn `2024Q4`/`FY2024`) |
| **2. Flow 4 quý (TTM)** | `net_revenue @ TTM@2024-12-31` | `net_revenue_ttm @ 2024Q4` | Prompt chỉ minh họa `roe_ttm @ TTM@2024-12-31`; với chỉ số flow 4 quý khác, `df` không có nhãn `TTM@...` |
| **3. Biên cả năm, điểm %** | `gross_margin_yoy_pp @ FY2024` | `gross_margin_ytd_yoy_pp @ FY2024` | Khớp B0/C nếu theo Ví dụ 4 (`net_margin_yoy_pp @ FY2024`, [methods.py:L84-L86](../../src/fin_assistant/pipelines/methods.py#L84-L86)) |
| **4. Số dư (`stock`)** | `total_assets @ 2024-12-31` | `total_assets @ 2024Q4` | Bảng wide `df` giữ kỳ `2024Q4` / `FY2024` ([wide_table.py:L71-L72](../../src/fin_assistant/pipelines/wide_table.py#L71-L72)), đi thẳng qua `methods.py:L204` |
| **5. Tỷ lệ số dư (`ratio_stock`)** | `liabilities_to_equity @ 2024-12-31` | `liabilities_to_equity @ 2024Q4` | Bảng wide `df` giữ kỳ `2024Q4` / `FY2024` (Ví dụ prompt A không ép chuyển sang `YYYY-MM-DD`) |

**Kết luận rà soát phía A & thống nhất đề xuất của TV2 (Cúc):**
- **Phương pháp A có rủi ro lệch nhãn ở cả 5 dạng (không chỉ dạng 4 và 5):** kết quả của A thường đã có sẵn `answer_type`, nên đi thẳng qua nhánh passthrough ở `_normalize_semantic_payload` ([methods.py:L204](../../src/fin_assistant/pipelines/methods.py#L204)) mà không qua `normalize_metric_for_eval` hay `normalize_period_label`. Hệ quả là: Dạng 1 tên `metric` do model tự đặt; Dạng 2 bảng wide không có nhãn `TTM@...` cho chỉ số flow; Dạng 3 chỉ khớp khi model làm theo Ví dụ 4 (không có gì bảo đảm bắt buộc); Dạng 4–5 giữ nguyên nhãn kỳ `2024Q4`/`FY2024` của bảng wide.
- TV3 nhất trí hoàn toàn với phương án 2 tầng của Cúc:
  - **(a) Kết quả chính:** giữ chấm **khớp chính xác** theo đúng quy ước đã đăng ký trước.
  - **(b) Phân tích độ nhạy (có điều kiện):** nhờ **TV5 (Linh)** đếm giúp (chỉ lấy số đếm): *(1) có bao nhiêu câu Gold thuộc 5 dạng trên*, và *(2) có bao nhiêu lượt của **B lẫn A** (trên cả 5 dạng) đúng giá trị nhưng lệch nhãn*. Nếu `> 0`, chạy thêm bảng **phân tích độ nhạy** trên raw log cũ cho **tất cả 4 phương pháp** bằng đúng bảng tương đương cơ học 5 dạng (ghi rõ trong biên bản đây là hậu kiểm bổ sung sau khi đã có dự đoán, không chạy lại Test); nếu cả hai số đếm đều bằng `0` thì bỏ qua bước `(b)`.

### 6 điểm kiểm Gold Có/Không gửi TV5 (Linh) rà trên `keeper/gold.json` & `mapping` (không lộ nội dung Test)
1. **Tên `metric` trong `metric_by_family`:** Tất cả các họ dùng chỉ số danh mục có nằm trong **56 tên chuẩn** của B0/C (`labels.py`, không có `_yoy_delta`, `_ytd...`, `_ttm`) hay chưa? (Có / Không)
2. **`metric` của các họ `needs_clarification`:** Các câu `needs_clarification` có dùng đúng **tên gốc** trong 16 chỉ số danh mục không? (Có / Không)
3. **Thang đo `pp` / `percentage_point`:** Giá trị trong Gold niêm phong ở **thang phân số** (`-0.00167`) hay **thang ×100** (`-0.167`)?
4. **Kỳ số dư & TTM:** Các câu số dư/tỷ lệ số dư đã chuẩn hóa về `YYYY-MM-DD`, và TTM về `TTM@YYYY-MM-DD` chưa? (Có / Không)
5. **Ứng viên ngân hàng (`candidates`):** Từ vựng trong Gold có khớp quy tắc `bank_nii -> net_interest_income`, `bank_toi -> total_operating_income` và giữ nguyên `bank_interest_income` không? (Có / Không)
6. **Cảnh báo `override`:** Các câu có cảnh báo bắt buộc đã được điền đủ `required_warning_codes` khớp 19 mã chuẩn của Output Contract chưa? (Có / Không)

---

## 4. Đặc tả thay đổi tối thiểu đề xuất cho TV5 (Linh) khi cài đặt Scorer v1.2

Sau khi 4 bên ký duyệt bảng ở Mục 5, TV5 (Linh) chỉ cần thực hiện 4 cập nhật tương thích ngược sau đây trong phân hệ đánh giá:

1. **`src/fin_assistant/evaluation/models.py`:**
   - Đổi khai báo `GoldCase.metric: str | None = None` và trong `GoldCase.from_dict` ([models.py:L103](../../src/fin_assistant/evaluation/models.py#L103)) chỉ ép `str(...)` khi `data.get("metric") is not None`.
2. **`src/fin_assistant/evaluation/scorer.py`:**
   - Tại `score_case` ([scorer.py:L129-L130](../../src/fin_assistant/evaluation/scorer.py#L129-L130)): nếu `gold.metric is None`, kiểm tra `isinstance(m, str) and bool(m.strip()) and m != "unresolved"` (nếu không đạt thì thêm `"metric missing"` hoặc `"metric unresolved"`); ngược lại giữ so khớp chuỗi cứng `prediction.get("metric") != gold.metric` (tự động loại `"unresolved"`).
   - Tại `score_case` ([scorer.py:L127-L128](../../src/fin_assistant/evaluation/scorer.py#L127-L128)): giữ so khớp chặt mặc định, nhưng cho phép `prediction.get("answer_type") == "table"` khi `gold.status in {"missing_data", "not_meaningful"}`, `gold.answer_type == "action"` và `prediction.get("value") is None`.
   - Tại `score_case` ([scorer.py:L156-L159](../../src/fin_assistant/evaluation/scorer.py#L156-L159)): riêng cho họ xung đột cơ sở ROE (`conflicting_ownership_scope`, khi `gold.required_candidates == {"roe_ttm", "roe_total"}`), khai triển token output `roe_basis` → `{"roe_ttm", "roe_total"}` trước phép kiểm tập con `required_candidates`, áp dụng như nhau cho B0/A/B/C (không làm thay đổi kiểm tra `metric != "unresolved"` hoặc `period`) theo [tv4-de-xuat-ky-v12.md](./tv4-de-xuat-ky-v12.md).
   - Cập nhật `"scorer_version": "1.2"` tại `score_batch_by_family` ([scorer.py:L236](../../src/fin_assistant/evaluation/scorer.py#L236)) và đối chiếu lại với các fixture giả trong [test_phase3_contract_review_synthetic.py](../../tests/pipelines/test_phase3_contract_review_synthetic.py) và [test_phase3_label_parity_audit.py](../../tests/pipelines/test_phase3_label_parity_audit.py).
3. **`src/fin_assistant/evaluation/phase3_gold.py`:**
   - Cho phép `metric_by_family[family]` nhận `None` nếu còn họ ghép nằm ngoài 56 tên chuẩn đã được 4 bên duyệt.
   - Bổ sung bước chuẩn hóa đơn vị tất định: `pct` → `ratio` chia `value` và `abs_tol` cho `100`; `percentage_point` → `pp` (chia `value` và `abs_tol` cho `100`, giữ `rel_tol` khi nguồn dùng công thức ×100; giữ nguyên nếu Gold gốc đã ở thang phân số). Các unit test `v1.2` của TV5 cho quy đổi `pp` cần bao phủ cả số âm, chia `abs_tol` (giữ `rel_tol`) và trường hợp đầu vào đã ở thang phân số.
   - Ánh xạ `source.get("required_warning")` sang `required_warning_codes` nếu nguồn có trường này.
4. **`scripts/score_phase3.py`:**
   - Giữ nguyên toàn bộ cơ chế kiểm tra hash niêm phong; chạy với `mapping_v1.2.json` (có `reviewed_by` đủ 4 bên), `scorer_gold_v1.2.json`, và ghi kết quả ra tệp mới dưới `runs/` (ví dụ `tv5-score-v1.2.json`) để không ghi đè bản `v1.1`.

---

## 5. Bảng ký duyệt 4 bên (Sign-off)

### Xác nhận cuối của TV3 (Lanh) ngày 14/12/2026 (theo phiếu đính chính [tv4-de-xuat-ky-v12.md](./tv4-de-xuat-ky-v12.md))

TV3 xác nhận đồng thuận hoàn toàn với bản đính chính của TV4 ([tv4-de-xuat-ky-v12.md](./tv4-de-xuat-ky-v12.md)) và xác nhận của TV5 (Linh), thay thế phương án cũ tại `7827260`:
1. **Đính chính căn cứ:** Rút lại viện dẫn hằng `ROE_CLARIFY_METRIC` (`b0/parser.py:L136-L143`) và Dev `D213` — khớp phân tích của Cúc rằng hai căn cứ đó dành cho câu thiếu thông tin (`missing_period`), còn câu xung đột hai cơ sở đi qua nhánh `@ambiguous_roe` ([b0/parser.py:L351-L352,L387-L393](../../src/fin_assistant/b0/parser.py#L351-L393)).
2. **`metric = null` cho cả 9 họ ghép (8 họ tính đại lượng ghép + họ thứ 9 `conflicting_ownership_scope`):** Nhất trí dùng `metric = null` phía Gold cho toàn bộ 9 họ ghép (do TV5 liệt kê đích danh trong `mapping_v1.2.json`). Mọi phương pháp `B0/A/B/C` vẫn bắt buộc xuất `metric` là chuỗi khác rỗng sau khi bỏ khoảng trắng và **khác `"unresolved"`** (`metric = "unresolved"` vẫn trượt kiểm tra `metric`).
3. **Quy tắc `candidates` cho xung đột cơ sở ROE (`conflicting_ownership_scope`):** Nhất trí đặt `status = "needs_clarification"`, `period = "FY2024"`, Gold chuyển đổi yêu cầu tập `{"roe_ttm", "roe_total"}`, và trước phép kiểm tập con cho phép **khai triển token `roe_basis` → `{"roe_ttm", "roe_total"}`** theo từ vựng của bản khóa (`CLARIFY_TOKENS` / `method_c/prompt.py:L121-L122`), **áp dụng như nhau cho B0/A/B/C** (`["period", "roe_basis"]` đạt `candidates`, `["period"]` thì thiếu).
4. **Giữ nguyên các điểm đã thống nhất:** `FY2024` cho 5 câu chênh lệch ROE/ROA và các họ ghép cả năm còn lại; chia `value` và `abs_tol` cho `100` (giữ `rel_tol`) với 15 Gold `pp` dùng công thức ×100; giữ nguyên `bank_interest_income`, không bổ sung ứng viên ngân hàng hay cảnh báo bắt buộc; và bỏ bảng phân tích độ nhạy `(b)` do cả 2 số đếm của TV5 đều bằng `0`.

| Thành viên | Vai trò | Phạm vi xác nhận | Trạng thái |
|---|---|---|---|
| **Lanh (TV3)** | Output Contract & Pipeline A/B | Đã chốt Quy tắc 1–6, rà A/B, đính chính `output-contract.md`, rút phương án `7827260` và xác nhận bản đính chính TV4 (`metric=null` cho cả 9 họ ghép vẫn loại `"unresolved"`, khai triển `roe_basis` → `{"roe_ttm", "roe_total"}` đều cho B0/A/B/C, `FY2024`, chia 100 cho 15 Gold `pp`, bỏ độ nhạy `(b)`) (14/12/2026) | **Đã xác nhận chốt cuối** |
| **Hiền (TV4)** | Test Keeper & Runner | Theo phiếu TV4 cập nhật, chọn metric Gold null cho xung đột ROE và khai triển roe_basis khi kiểm candidates. | TV4 xác nhận. Chờ quyết định chung. |
| **Cúc (TV2)** | Semantic Layer, B0 & C | Xác nhận `UNRESOLVED_METRIC` (luôn sai hành vi), `ok/table`, nhãn kỳ `labels.py`, 56 tên chuẩn, giữ `bank_interest_income` ở GĐ3, chia 100 cho 15 Gold `pp` (giữ `rel_tol`), `FY2024` cho các họ ghép kể cả chênh lệch ROE/ROA, `metric=null` cho 9 họ ghép, bỏ độ nhạy `(b)` và bảng đếm `c_outcome`. Điểm ROE theo [phiếu TV4](tv4-de-xuat-ky-v12.md) (`9875821`): hai câu xung đột cơ sở dùng `metric=null`, `period=FY2024`, Gold candidates `{roe_ttm, roe_total}`, khai triển `roe_basis` chỉ cho họ `conflicting_ownership_scope`, áp dụng như nhau cho B0/A/B/C. Thay phương án `roe_ttm` cũ tại `7827260` (TV3 đã rút tại `41dadfd`). Ghi chú: B0 vẫn trượt hai câu này (`unresolved`); C hưởng lợi từ quy tắc `roe_basis` (14/12/2026) | **Đã xác nhận** |
| **Linh (TV5)** | Bộ chuyển Gold, Bộ chấm & Bootstrap | Đã báo 2 số đếm `(b) = 0`, 15 Gold `pp` ×100 & không cần bổ sung ứng viên/cảnh báo; chờ khóa mapping & chấm chính thức `v1.2` sau khi Cúc xác nhận | Sẵn sàng khóa & chấm `v1.2` |
