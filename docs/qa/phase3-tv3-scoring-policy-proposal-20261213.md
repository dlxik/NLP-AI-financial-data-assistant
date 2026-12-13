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

### Quy tắc 1: So khớp `metric` với 9 họ ghép ngoài danh mục 16 chỉ số
- **Quy tắc chốt:**
  - Đối với các câu thuộc danh mục chỉ số chuẩn (16 chỉ số Semantic Layer / tập Dev): giữ nguyên so khớp chuỗi chính xác `prediction.get("metric") == gold.metric`.
  - Đối với 9 họ ghép ngoài danh mục (`asset_funding_bridge`, `conflicting_ownership_scope`, `equity_profit_reconciliation_residual`, `funding_growth_contribution`, `nci_contribution_profit_change`, `ownership_profit_mix_change`, `parent_equity_change_bridge`, `profit_growth_acceleration_gap`, `roe_roa_spread`): đặt `GoldCase.metric = None` (trong tệp `mapping_v1.2.json` ghi giá trị đặc biệt `null` hoặc `"__non_empty__"` kèm danh sách `reviewed_by` đủ 4 bên). Khi `gold.metric is None`, bộ chấm chỉ kiểm tra điều kiện hợp lệ Output Contract: `isinstance(prediction.get("metric"), str) and bool(prediction.get("metric").strip())`; nếu rỗng hoặc không phải chuỗi thì báo lỗi `"metric missing"`.
- **Căn cứ hợp đồng:** [contract.py:L602-L605](../../src/fin_assistant/pipelines/contract.py#L602-L605), [b0/output.py:L47,L57,L116](../../src/fin_assistant/b0/output.py#L47-L57), [method_c/executor.py:L40-L45](../../src/fin_assistant/method_c/executor.py#L40-L45). Bốn prompt A/B/C không chứa 9 tên `family_id`, và B0/C khi từ chối ngoài ngôn ngữ trả `UNRESOLVED_METRIC = "unresolved"`.
- **Tác động dự kiến:** Chấm dứt tình trạng 372/372 output bị gắn cứng `metric mismatch` (xử lý `SYN_C01`, `SYN_C02`), đồng thời vẫn chặn các dự đoán thiếu hoặc rỗng `metric`.

### Quy tắc 2: Kiểm tra `answer_type` (`single` / `table` / `action`)
- **Quy tắc chốt:**
  - Khi `gold.status == "ok"`: giữ so khớp chặt `prediction.get("answer_type") == gold.answer_type`. TV5 & TV4 rà lại các câu trong Gold niêm phong có bản chất trả bảng nhiều mã/lọc hợp lệ (`ok/table`) để khai báo `answer_type = "table"` và `rows` trong `overrides` (không thay đổi giá trị gốc).
  - Khi `gold.status == "empty_valid"`: bắt buộc `answer_type == "table"` và `rows == []`.
  - Khi `gold.status in {"needs_clarification", "not_applicable"}`: bắt buộc `answer_type == "action"`.
  - Khi `gold.status in {"missing_data", "not_meaningful"}`: chấp nhận `answer_type == "action"`, và **chấp nhận thêm `answer_type == "table"`** với điều kiện `prediction.get("value") is None`.
- **Căn cứ hợp đồng:** [output-contract.md:L89-L94](../specs/output-contract.md#L89-L94), [b0/output.py:L158](../../src/fin_assistant/b0/output.py#L158), `PipelineOutput.from_multi_dict` ([contract.py:L504](../../src/fin_assistant/pipelines/contract.py#L504)) và `validate_output_contract` ([contract.py:L657-L666](../../src/fin_assistant/pipelines/contract.py#L657-L666)) vốn đặt và chấp nhận `answer_type = "table"` cho `MultiResult` mang trạng thái `missing_data`/`not_meaningful`.
- **Tác động dự kiến:** Xử lý dứt điểm độ lệch `Lệch answer_type > Lệch status` đã quan sát ở B0 và B trên các câu bảng/hành động (xử lý `SYN_C03`, `SYN_C04`).

### Quy tắc 3: Chuẩn hóa `unit`, `value` và `abs_tol` khi chuyển Gold
- **Quy tắc chốt:** Đồng bộ `convert_keeper_gold` ([phase3_gold.py:L56-L59](../../src/fin_assistant/evaluation/phase3_gold.py#L56-L59)) với quy tắc đã chốt ở [output-contract.md:L121-L123](../specs/output-contract.md#L121-L123) và [export-dev.mjs:L49-L53](../../benchmark/phase2/export-dev.mjs#L49-L53):
  - Nếu nguồn ghi `unit == "pct"`: đổi thành `unit = "ratio"`, chia `value` và `abs_tol` cho `100` (giữ nguyên `rel_tol`).
  - Nếu nguồn ghi `unit == "percentage_point"`: đổi thành `unit = "pp"` (giữ nguyên `value`, `abs_tol`, `rel_tol`).
  - Các đơn vị chuẩn (`"VND"`, `"ratio"`, `"pp"`, `"times"`) giữ nguyên.
- **Căn cứ hợp đồng:** Output Contract quy định đơn vị chuẩn cho hệ thống là `"ratio"`, `"pp"`, `"VND"`, `"times"`. Phép đổi thực hiện tất định trong `convert_keeper_gold`, tuyệt đối không sửa `keeper/gold.json`.
- **Tác động dự kiến:** Tránh lỗi kép vừa `unit mismatch` vừa `value outside tolerance` khi Gold gốc lưu dạng phần trăm thô (xử lý `SYN_C06`).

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
  - TV5 đối chiếu từ vựng `candidates` theo [output-contract.md:L131](../specs/output-contract.md#L131) (`bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income`, `bank_interest_income` → `interest_income`) và điền vào `overrides` nếu cần; giữ nguyên quy tắc định vị cảnh báo (`ticker` / `period` / `item_code`) của `evaluation/warnings.py`.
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

## 3. Đặc tả thay đổi tối thiểu đề xuất cho TV5 (Linh) khi cài đặt Scorer v1.2

Sau khi 4 bên ký duyệt bảng ở Mục 4, TV5 (Linh) chỉ cần thực hiện 4 cập nhật tương thích ngược sau đây trong phân hệ đánh giá:

1. **`src/fin_assistant/evaluation/models.py`:**
   - Đổi khai báo `GoldCase.metric: str | None = None` và trong `GoldCase.from_dict` ([models.py:L103](../../src/fin_assistant/evaluation/models.py#L103)) chỉ ép `str(...)` khi `data.get("metric") is not None`.
2. **`src/fin_assistant/evaluation/scorer.py`:**
   - Tại `score_case` ([scorer.py:L129-L130](../../src/fin_assistant/evaluation/scorer.py#L129-L130)): nếu `gold.metric is None`, kiểm tra `isinstance(prediction.get("metric"), str) and bool(prediction.get("metric").strip())` (nếu không đạt thì thêm `"metric missing"`); ngược lại giữ so khớp chuỗi cứng `prediction.get("metric") != gold.metric`.
   - Tại `score_case` ([scorer.py:L127-L128](../../src/fin_assistant/evaluation/scorer.py#L127-L128)): giữ so khớp chặt mặc định, nhưng cho phép `prediction.get("answer_type") == "table"` khi `gold.status in {"missing_data", "not_meaningful"}`, `gold.answer_type == "action"` và `prediction.get("value") is None`.
   - Cập nhật `"scorer_version": "1.2"` tại `score_batch_by_family` ([scorer.py:L236](../../src/fin_assistant/evaluation/scorer.py#L236)) và đối chiếu lại với 6 fixture giả `SYN_C01`..`SYN_C06` trong [test_phase3_contract_review_synthetic.py](../../tests/pipelines/test_phase3_contract_review_synthetic.py).
3. **`src/fin_assistant/evaluation/phase3_gold.py`:**
   - Cho phép `metric_by_family[family]` nhận `None` (hoặc giá trị đánh dấu `"__non_empty__"` quy về `None`) cho các họ ghép ngoài danh mục đã được 4 bên duyệt.
   - Bổ sung bước chuẩn hóa đơn vị tất định (`pct` → `ratio` chia `value` và `abs_tol` cho `100`; `percentage_point` → `pp`) trước khi tạo `row`.
   - Ánh xạ `source.get("required_warning")` sang `required_warning_codes` nếu nguồn có trường này.
4. **`scripts/score_phase3.py`:**
   - Giữ nguyên toàn bộ cơ chế kiểm tra hash niêm phong; chạy với `mapping_v1.2.json` (có `reviewed_by` đủ 4 bên), `scorer_gold_v1.2.json`, và ghi kết quả ra tệp mới dưới `runs/` (ví dụ `tv5-score-v1.2.json`) để không ghi đè bản `v1.1`.

---

## 4. Bảng ký duyệt 4 bên (Sign-off)

| Thành viên | Vai trò | Phạm vi xác nhận | Trạng thái |
|---|---|---|---|
| **Lanh (TV3)** | Output Contract & Pipeline A/B | Đã chốt đề xuất Quy tắc 1–6 (13/12/2026) | **Đã xác nhận** |
| **Linh (TV5)** | Bộ chuyển Gold, Bộ chấm & Bootstrap | Rà 6 quy tắc với Gold niêm phong, cài `v1.2` & chạy chấm chính thức | Chờ xác nhận |
| **Hiền (TV4)** | Test Keeper & Runner | Rà `overrides` (`ok/table`, `period`, `warning`) & xác nhận hash `v1.2` | Chờ xác nhận |
| **Cúc (TV2)** | Semantic Layer, B0 & C | Xác nhận quy tắc `unresolved`, `period` (`labels.py`) & bảng đếm `c_outcome` | Chờ xác nhận |
