# Báo cáo Thực nghiệm Dev GĐ4 — TV3 (LLM & Query Planner)

- **Ngày:** 2026-12-20
- **Nhánh:** `lanh` (đã merge `origin/main` tại `93511d5` để có `C2.1` `v21.py` và `source_report_id`)
- **Dữ liệu kiểm chứng:**
  - **27 câu Dev mới:** `runs/phase4/dev-27-v1.1.zip` (SHA-256 `ea12894c5bf4c548e1ccbb9faa181e5d297054d6feae9339fe8ed2ceb6e38a09`)
  - **38 câu Dev cũ:** [real-cases.json](../../benchmark/dev/phase2/real-cases.json)
  - **Snapshot v2.0:** `fact_financials_vn30_v2.0.csv` (**9.578** dòng, SHA-256 `9e299c28f7fccb73a552b8885887cb146b240e29cff721d0b3b6b34dfcc1765e` — `snapshot_matches_dev_zip: true`); `fact_financials_wide_v2.0.csv` (**868** dòng, SHA-256 `99fd77b173f906922c2ab7bab0568c432621fea662d3670f2b326e87bd5393c3`)
- **Cam kết cách ly:** Không mở/đọc/sửa gói `runs/phase4/tv5-review-36.zip`; không sửa mã GĐ3 đã khóa.

---

## 1. Ma trận thí nghiệm & Tài nguyên phần cứng

| # | Model | Kiến trúc | Trạng thái | Ghi chú tài nguyên |
|---|---|---|---|---|
| 1 | `qwen2.5:3b` (Q4_K_M, `1.9 GB`) | `C2.1` (`c-query-2.1`) | **Đã chạy đủ 27 Dev mới & 38 Dev cũ** | Chạy vừa GPU (`2.59 / 4.00 GB` VRAM) |
| 2 | `qwen2.5:3b` (Q4_K_M, `1.9 GB`) | `C2.2` (`c-query-2.2`) | **Đã chạy đủ 27 Dev mới (v0.2, v0.3, v0.4) & 38 Dev cũ (v0.4)** | Chạy vừa GPU, ổn định |
| 3 | `qwen2.5:7b` (Q4_K_M, `4.7 GB`) | `C2.2` (`c-query-2.2`) | **Đã chạy 9 câu phân tầng phủ 9/9 họ Dev mới (v0.3 & v0.4)** | Tràn sang CPU/RAM (`61–97 s/câu`, 0 OOM) |
| 4 | `27B` | `C2.2` | **Không khả thi cục bộ** (sẵn cấu hình API mẫu) | Máy có `RTX 3050 Laptop 4 GB VRAM`, `16.85 GB RAM` (còn ~`1.2–1.5 GB` trống), ổ C trống `34.7 GB`, Ollama `0.5.7`, chưa có API key Cloud trên máy. Cấu hình sẵn: [llm.phase4.27b.example.json](../../configs/llm.phase4.27b.example.json). |

---

## 2. Kết quả trên 27 câu Dev mới (`dev-27-v1.1.zip`, Snapshot v2.0)

Đánh giá tách riêng `first_pass` (1 lượt) và `repair` (tối đa 3 lượt), `seed = 11`, `temperature = 0`:

| Phương pháp | Model | Chế độ | N | Đúng hành vi | Đúng số (`ok`) | Clarify | Sai âm thầm | Từ chối | Lỗi thực thi | Lượt gọi LLM | Prompt / Comp tokens | TB ms/câu | Ước tính 216 lượt (phút) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `B0` | — | `first_pass` | 27 | `1/27` | `1/23` | `0/2` | 10 | 0 | 0 | 0 | 0 / 0 | 0.87 | 0.00 |
| `C1` | `qwen2.5:3b` | `first_pass` | 27 | `2/27` | `1/23` | `1/2` | 7 | 0 | 18 | 27 | 116.832 / 1.659 | 2.167 | 7.80 |
| `C1` | `qwen2.5:3b` | `repair` | 27 | `2/27` | `1/23` | `1/2` | 8 | 17 | 0 | 47 | 204.642 / 2.684 | 2.838 | 10.22 |
| `C2.1` | `qwen2.5:3b` | `first_pass` | 27 | `0/27` | `0/23` | `0/2` | 2 | 0 | 24 | 27 | 16.149 / 1.349 | 2.127 | 7.66 |
| `C2.1` | `qwen2.5:3b` | `repair` | 27 | `0/27` | `0/23` | `0/2` | 2 | **21** | 3 | 56 | 35.623 / 3.110 | 3.784 | 13.62 |
| `C2.2 v0.2` | `qwen2.5:3b` | `first_pass` | 27 | `4/27` | `1/23` | `2/2` | 14 | 0 | 9 | 27 | 95.340 / 8.675 | 8.148 | 29.33 |
| `C2.2 v0.2` | `qwen2.5:3b` | `repair` | 27 | `4/27` | `1/23` | `2/2` | 15 | 0 | 7 | 44 | 157.210 / 14.145 | 13.067 | 47.04 |
| `C2.2 v0.3` | `qwen2.5:3b` | `first_pass` | 27 | **`6/27`** | **`4/23`** | `2/2` | 6 | 0 | 14 | 27 | 116.805 / 10.236 | 10.272 | 36.98 |
| `C2.2 v0.3` | `qwen2.5:3b` | `repair` | 27 | `5/27` | `3/23` | `2/2` | 9 | 0 | 11 | 54 | 236.900 / 19.291 | 18.772 | 67.58 |
| `C2.2 v0.4` | `qwen2.5:3b` | `first_pass` | 27 | `5/27` | `3/23` | `2/2` | **3** | 0 | 19 | 27 | 121.125 / 8.981 | 9.893 | 35.61 |
| `C2.2 v0.4` | `qwen2.5:3b` | `repair` | 27 | `5/27` | `3/23` | `2/2` | 11 | 0 | 11 | 58 | 264.335 / 19.760 | 20.621 | 74.24 |
| `C2.2 v0.3` | `qwen2.5:7b` | `first_pass` | 9 (9/9 họ) | `3/9` | `2/8` | `1/1` | 5 | 0 | 1 | 9 | 38.880 / 2.960 | 61.495 | 221.38 |
| `C2.2 v0.3` | `qwen2.5:7b` | `repair` | 9 (9/9 họ) | `3/9` | `2/8` | `1/1` | 5 | 0 | 1 | 11 | 47.810 / 3.619 | 77.797 | 280.07 |
| **`C2.2 v0.4`** | **`qwen2.5:7b`** | **`first_pass`** | **9 (9/9 họ)** | `5/9` | `4/8` | `1/1` | **1** | 0 | 3 | 9 | 40.320 / 3.226 | 75.894 | 273.22 |
| **`C2.2 v0.4`** | **`qwen2.5:7b`** | **`repair`** | **9 (9/9 họ)** | **`7/9` (77.8%)** | **`6/8` (75.0%)** | `1/1` | **1** | 0 | **1** | **12** | 54.125 / 4.263 | 96.982 | 349.13 |

- Nguồn log: `runs/phase4/c22-dev27-3b/`, `runs/phase4/c22-dev27-3b-v3/`, `runs/phase4/exp-dev27-3b-c21-c22/`, `runs/phase4/c22-dev27-7b-s9/`, `runs/phase4/c22-dev27-7b-s9-v4/`.
- Kiểm tra offline kế hoạch vàng: **27/27** câu `D401..D427` đạt `verify_c22_response == []`, `validate_output_contract == []`, `source_report_id` đầy đủ và `behavior_correct == True` ([test_c22_dev27_gold_plans.py](../../tests/c22/test_c22_dev27_gold_plans.py)).

### Chi tiết 9/9 họ trên `qwen2.5:7b` + `C2.2 v0.4` (`repair`)
- **Đạt (`7/9`):** `D407` (`asset_funding_bridge`), `D410` (`nci_contribution_profit_change`, tự sửa thành công ở lượt 2 nhờ verifier `metric_confusion`), `D413` (`roe_roa_spread`), `D416` (`profit_growth_acceleration_gap`), `D419` (`equity_profit_reconciliation_residual`), `D422` (`funding_growth_contribution`), `D425` (`conflicting_ownership_scope`).
- **Chưa đạt (`2/9`):** `D401` (trừ kép `equity_parent - nci`), `D404` (thêm bước `Q4 diff_pp` thừa nên verifier chặn hết 3 lượt).

---

## 3. Kiểm tra hồi quy trên 38 câu Dev cũ (Snapshot v2.0, `qwen2.5:3b`)

Nguồn log: `runs/phase4/exp-dev38-3b-b0-c21-c22/eval_summary.json`.

| Phương pháp | Chế độ | N | Đúng hành vi | Đúng số (`ok`) | Sai âm thầm | Từ chối | Lỗi thực thi | Lượt gọi LLM | Prompt / Comp tokens | TB ms/câu | Ước tính 216 lượt (phút) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `B0` | `first_pass` | 38 | `24/38` | `24/38` | 14 | 0 | 0 | 0 | 0 / 0 | 3.29 | 0.01 |
| `C2.1` | `first_pass` | 38 | `3/38` | `3/38` | 4 | 0 | 31 | 38 | 23.345 / 1.541 | 1.092 | 3.93 |
| `C2.1` | `repair` | 38 | `3/38` | `3/38` | 4 | 12 | 19 | 97 | 64.005 / 4.791 | 3.286 | 11.83 |
| `C2.2 v0.4` | `first_pass` | 38 | `16/38` | `16/38` | **3** | 0 | 19 | 38 | 171.089 / 10.162 | 7.112 | 25.60 |
| **`C2.2 v0.4`** | **`repair`** | 38 | **`17/38`** | **`17/38`** | **4** | **0** | 17 | 75 | 342.698 / 22.639 | 15.889 | 57.20 |

### Độ chính xác theo từng họ câu hỏi (Dev-38)

| Họ câu hỏi | `B0` | `C2.1 repair` | `C2.2 v0.4 repair` |
|---|---:|---:|---:|
| `lookup_revenue` (6) | `6/6` | `0/6` | **`6/6`** |
| `gross_margin` (6) | `5/6` | `0/6` | **`5/6`** |
| `lookup_bank_toi` (2) | `2/2` | `1/2` | **`2/2`** |
| `lookup_parent_profit` (5) | `3/5` | `0/5` | **`3/5`** |
| `lookup_bank_nii` (2) | `2/2` | `2/2` | `1/2` |
| `net_margin` (6) | `4/6` | `0/6` | `0/6` |
| `liabilities_equity` (6) | `1/6` | `0/6` | `0/6` |
| `roe_parent` (5) | `1/5` | `0/5` | `0/5` |

> **Phát hiện quan trọng trên Dev-38:** `C2.2 v0.4` vượt xa `C2.1` (`17/38` so với `3/38`, `4` sai âm thầm so với `14` của `B0`). Tuy nhiên, trên 3 họ tỷ lệ chuẩn (`net_margin`, `liabilities_equity`, `roe_parent`), model 3B cố tách thành 2–3 bước thô nhưng lại bỏ quên bước ghép cuối (`unused_steps@Q2`: 10/38 lượt `first_pass`) thay vì gọi thẳng 1 bước `lookup` chỉ số có sẵn trong Semantic Layer.

---

## 4. Phân tích lỗi phân rã Sub-query (`C2.1` vs `C2.2`)

### 4.1. Tại sao `C2.1` gần như thất bại hoàn toàn với `qwen2.5:3b`?
- **Dev-27 (`first_pass`):** `24/27` lỗi `c_language_error`:
  - `11/27` trả nhầm `kind="clarify"` và đặt mã cổ phiếu (`['GAS']`, `['SAB']`, `['VNM']`, ...) vào `candidates`.
  - `7/27` chọn `op="screen"` thiếu `cmp`/`threshold`.
  - `3/27` sinh nhãn kỳ sai (`'2024'`, `'FY2024 FY2025'`).
- **Dev-27 (`repair`):** **`21/27` thoái lui thành `unsupported`** (`20` `custom_arithmetic`, `1` `transform_outside_language`), dẫn đến **`0/27` đúng**.
- **Dev-38 (`first_pass`):** `16/38` lỗi `period_outside_language`, `10/38` `screen` thiếu `cmp`/`threshold`; `repair` có `12/38` từ chối `unsupported:custom_arithmetic`.

### 4.2. Các nhóm lỗi phân rã của `C2.2` (`qwen2.5:3b`)
- **Sai định dạng nhãn kỳ lai (`period_outside_language`):** `FY2024-12-31`, `FY2025-12-31`, `FY2024Q4`, `FY25`, `FY2023-FY2022` (Dev-27 v0.2: 7 ca; giảm sau v0.3/v0.4 nhưng vẫn còn `4–5` ca ở `repair` của 3B).
- **Kế hoạch cụt bước (`malformed` `output_step` / `unused_steps`):** Model đặt `output_step='Q3'` nhưng chỉ tạo `['Q1', 'Q2']` (Dev-27 `first_pass`: 4 ca; Dev-38 `repair`: 5 ca) hoặc không nối `Q1` vào `output_step='Q2'` (Dev-38 `first_pass`: 10 ca).
- **Đưa văn bản tự nhiên vào `operands`:** 2 ca Dev-27 & 3 ca Dev-38 `first_pass` (vd `'lookup npat VNM F...'`).
- **Nhầm chỉ tiêu & phép toán (bắt được một phần bởi verifier):** `metric_confusion` (`nci` BS thay vì `npat - npat_parent`), `duplicate_operands` (`add(Q2, Q2)` thay vì `avg(FY<t>, FY<t-1>)`), `unit_mismatch` (`ratio` vs `pp` vs `VND`).

---

## 5. Cải thiện đã áp dụng (v0.2 → v0.3 → v0.4) & Đề xuất tiếp theo

Đã triển khai và kiểm thử (`192 passed`, sau merge `origin/main` chạy `110 passed` trên `c22`, `method_c`, `source_report_id`, `tv4_phase4`):
- **Schema & Executor:** hỗ trợ `equity_total`/`nci`, tra thẳng `total_liabilities` ngân hàng trả `missing_data`, `divide(ratio, ratio) -> times`, chuẩn hóa `YYYY-12-31` → `FY<YYYY>` cho công thức ghép hỏi theo năm, truyền `source_report_id` đầy đủ.
- **Prompt (`c22-prompt-0.4`):** sửa lỗi đánh máy `FYYYYY` → `FY2024`, thêm ví dụ `pct_change`, làm rõ `nci` BS vs LNST CĐKKS, `avg` cho số dư bình quân, cấm thêm trường thừa (`order`/`top_n`/`cmp`/`threshold`) vào bước tính.
- **Verifier & Repair:** thêm `unused_steps`, `duplicate_operands`, `missing_avg_step`, `metric_confusion`, kiểm tra `expected_unit` vs đầu ra `VND`, `unit="times"`, phân biệt xung đột ROE (`D425`/`D426`) với chia cả hai phạm vi (`D427`).
- **Hiệu quả đo được:**
  - `qwen2.5:3b` Dev-27: sai âm thầm giảm **`14 → 6 → 3`** (`first_pass`), đúng số tăng **`1/23 → 4/23` (v0.3)**.
  - `qwen2.5:7b` Dev-27 (9/9 họ): đúng hành vi **`3/9 → 7/9` (`77.8%`)**, đúng số **`2/8 → 6/8` (`75.0%`)**, sai âm thầm **`5 → 1`**.

**Đề xuất vòng tiếp theo (ưu tiên cao):**
1. Ràng buộc **`pattern` regex cho trường `period`** và **`step_id` enum** ngay trong JSON Schema của `c22` (khi model hỗ trợ) để triệt tiêu nhóm `period_outside_language` và `output_step` không tồn tại.
2. Thêm quy tắc **ưu tiên 1 bước `lookup` cho 5 tỷ lệ chuẩn** (`gross_margin`, `net_margin`, `roe_ttm`, `roa_ttm`, `liabilities_to_equity`) khi câu hỏi không nêu công thức tự định nghĩa → giải quyết nhóm `0/6` `net_margin`, `0/6` `liabilities_equity`, `0/5` `roe_parent` trên Dev-38.
3. Thử **27B / 32B qua Cloud API** ([llm.phase4.27b.example.json](../../configs/llm.phase4.27b.example.json)) để hoàn thiện thí nghiệm #4.

---

## 6. Giao diện Demo M5

Đã hoàn thiện [demo_m5_app.py](../../scripts/demo_m5_app.py) và [demo_service.py](../../src/fin_assistant/c22/demo_service.py):
- Tự động nạp Snapshot v2.0 (nếu có cục bộ), fallback về kho giả lập `AAA` / `SYN_BANK` / `SYN_E`.
- Hỗ trợ chọn `B0`, `C2.2 (Offline JSON)`, `C2.2 (LLM)`, **`C2.1 (LLM)`**, `C1 (LLM)` cùng preset cấu hình `3B` / `7B` / `27B API`.
- Hiển thị đủ 5 mục M5: câu hiểu lại (`decomposition`), kết quả định dạng (`VND` / `ratio` / `pp` / `times`), từng bước tính + công thức + `first_error_step`, cảnh báo + khuyến cáo, và bảng truy vết đếm rõ số ô gắn `source_report_id` kèm lịch sử `repair` (`c_attempts`) và thống kê token/độ trễ.
- Đã kiểm tra biên dịch `py_compile` sạch và `streamlit` đã cài sẵn trên máy.

---

## 7. Rà soát bản sửa TV2 (`434a071`) & Kết quả chạy lại `c-exec-2.2-proto.1` + `c22-prompt-0.5`

Đã merge fast-forward `origin/cuc` (`434a071`, bao gồm `origin/main` `05a890d`) vào nhánh `lanh`.

### 7.1. Xác nhận kỹ thuật phần `verifier.py` (TV3)
- **U3 (`_TIMES_CUE_RE` nhận `"bằng bao nhiêu lần"`):** Đồng ý. Đã kiểm toàn bộ 65 câu Dev — 8/8 câu `times` đều khớp chính xác (`D415`, `D427`, và 6 câu `liabilities_equity`).
- **U4 (dùng chung `schema.calc_unit`, không tin `step.unit` do mô hình khai):** Đồng ý. Triệt tiêu hoàn toàn lệch logic suy đơn vị giữa `executor` và `verifier`, đồng thời sửa đúng lỗi báo nhầm `change="yoy"` thành `VND`.
- **Quy tắc `plan.output_unit != inferred_out_unit` (có điều kiện `inferred_out_unit != asked`):** Ổn và an toàn để gộp vào `main`. Trên toàn bộ **74 câu thực nghiệm chạy lại** (`27` Dev-27 3B + `38` Dev-38 3B + `9` Dev-27 7B), quy tắc này chỉ kích hoạt đúng **1 lượt repair duy nhất** (ở Dev-27 3B, và mô hình tự sửa sạch, `0` lỗi cuối).
- **Cập nhật Prompt (`c22-prompt-0.5`):** Đã bổ sung hướng dẫn `VND / VND` + `"bằng bao nhiêu lần"` → `times` và ưu tiên `lookup` 1 bước cho chỉ số tỷ lệ có sẵn trong bảng 18 chỉ số ([prompt.py](../../src/fin_assistant/c22/prompt.py), [llm.phase4.ollama7b.json](../../configs/llm.phase4.ollama7b.json)).
- **Kiểm thử offline sau gộp:** `pytest tests/c22 -rs` đạt **`86 passed, 0 skipped, 1 warning in 2.03s`**; bộ hồi quy (`method_c`, `pipelines`, `evaluation`, `test_tv4_dev38`, `test_tv4_phase4`, `test_tv4_blind`) qua **100%**.

### 7.2. So sánh trước (`proto` / `v0.4`) và sau (`proto.1` / `v0.5`)

| Tập & Nguồn | Model | Bản C2.2 | `first_pass` | `repair` | Sai âm thầm (`fp`/`rep`) | Lỗi thực thi (`fp`/`rep`) | Lượt gọi LLM (`fp`/`rep`) | TB ms/câu (`fp`/`rep`) | Lượt kích hoạt `output_unit` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Dev-27 (Snapshot v2.0) | `qwen2.5:3b` | `proto` + `v0.4` | `5/27` | `5/27` | `3 / 11` | `19 / 11` | `27 / 58` | `9.893 / 20.621` | — |
| **Dev-27 (Snapshot v2.0)** | **`qwen2.5:3b`** | **`proto.1` + `v0.5`** | `2/27` | **`7/27`** (`5/23` số, `2/2` clarify) | **`2 / 6`** | `23 / 14` | `27 / 66` | `10.619 / 23.543` | **1** (sửa sạch) |
| Dev-38 (Snapshot v2.0) | `qwen2.5:3b` | `proto` + `v0.4` | `16/38` | `17/38` | `3 / 4` | `19 / 17` | `38 / 75` | `7.112 / 15.889` | — |
| **Dev-38 (`legacy`)** | **`qwen2.5:3b`** | **`proto.1` + `v0.5`** | **`21/38`** | **`21/38`** | **`0 / 6`** | `17 / 10` | `38 / 67` | `6.857 / 14.658` | **0** |
| Dev-27 (9/9 họ, Snapshot v2.0) | `qwen2.5:7b` | `proto` + `v0.4` | `5/9` | `7/9` (`6/8` số) | `1 / 1` | `3 / 1` | `9 / 12` | `75.894 / 96.982` | — |
| **Dev-27 (9/9 họ, Snapshot v2.0)** | **`qwen2.5:7b`** | **`proto.1` + `v0.5`** | `3/9` | `6/9` (`5/8` số) | **`1 / 1`** | `5 / 2` | `9 / 17` | `68.327 / 130.484` | **0** |

- **Nguồn log mới:** `runs/phase4/exp-dev27-3b-c22-proto1/`, `runs/phase4/exp-dev38-legacy-3b-c22-proto1/`, `runs/phase4/exp-dev27-7b-s9-c22-proto1/`.
- **Chi tiết 6 câu `liabilities_equity` (`"bằng bao nhiêu lần"`) trên Dev-38 `legacy` (`3B repair`):** **4/6 câu** (`D2R14`, `D2R26`, `D2R30`, `D2R34`) đã tính **đúng số và đúng đơn vị `times`**, chỉ trượt `metric mismatch` do mô hình đặt `output_metric="formula"` thay vì `"liabilities_to_equity"`; 2 câu còn lại (`D2R18`, `D2R22`) kẹt `unused_steps@Q3`.
- **Chi tiết 9/9 họ Dev-27 trên `7B` (`proto.1` + `v0.5`, `repair`):** Đạt **6/9** (`D407`, `D410`, `D416`, `D419`, `D422`, `D425`); còn `D401` (trừ kép `equity_parent - nci`), `D404` (`unused_steps@Q4`), `D413` (`malformed` tham chiếu `'total_assets FY2023'`).

---

## 8. Cải thiện vòng `C2.2 v0.6` (Surgical Repair, Ràng buộc Kế toán & Suy mã Chỉ số)

*(Không thêm regex `pattern` hay enum `Q1..Q16` vào JSON Schema vì phép đo thực nghiệm trên Ollama `0.5.7` cho thấy làm chậm 4–5× lên `35–40 s/câu`.)*

### 8.1. Các thay đổi chính (`c22-prompt-0.6`, vẫn trên `c-exec-2.2-proto.1`)
- **`schema.py`:** Chặn `step_id` dành riêng (`output_step`, `output`, `result_step`), thêm gợi ý sửa cụ thể cho nhãn kỳ lai (`FY2025-12-31` → `FY2025` / `2025-12-31`), hướng dẫn rõ cách tách bước `op="lookup"` khi `operands` chứa chuỗi tự do.
- **`verifier.py`:**
  - `table_operand_not_allowed`: chặn đưa bước trả bảng nhiều mã (`rank`, `screen`, `universe`, `len(tickers) > 1`) vào phép tính (mục #6 báo cáo TV2).
  - Chặn trừ kép `subtract(equity_parent, nci)` (`metric_confusion`).
  - Chặn `roe_ttm` khi hỏi `"ROE toàn bộ"`, chặn `roe_ttm`/`roe_total`/`roa_ttm` khi hỏi `"thay vì bình quân"`, chặn `npat_parent` khi hỏi `"LNST toàn bộ / hợp nhất"`, và bắt buộc `subtract(npat, npat_parent)` khi hỏi LNST CĐKKS.
- **`executor.py`:** Tự suy mã chỉ số chuẩn (`liabilities_to_equity`, `gross_margin`, `net_margin`) khi kế hoạch ghép đúng công thức 1 bước của danh mục (giữ `"formula"` cho công thức ghép nhiều bước khác).
- **`pipeline.py` & `prompt.py`:** **Surgical repair** — gửi kèm `[JSON LƯỢT TRƯỚC CỦA BẠN]` rút gọn (≤ 1.600 ký tự) để mô hình chỉ sửa đúng phần lỗi thay vì viết lại từ đầu.
- **Kiểm thử offline:** `pytest tests/c22 -rs` đạt **`86 passed, 0 skipped, 1 warning in 4.16s`**; bộ hồi quy toàn dự án (`method_c`, `pipelines`, `evaluation`, `test_tv4_dev38`, `test_tv4_phase4`, `test_tv4_blind`) qua **100%**.

### 8.2. So sánh trực tiếp `v0.5` vs `v0.6` (cùng `c-exec-2.2-proto.1`, `seed = 11`)

| Tập & Nguồn | Model | Bản | `first_pass` | `repair` | Sai âm thầm (`fp`/`rep`) | Lỗi thực thi (`fp`/`rep`) | Lượt gọi (`fp`/`rep`) | TB ms/câu (`fp`/`rep`) | Log |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| Dev-27 (Snapshot v2.0) | `qwen2.5:3b` | `v0.5` | `2/27` | `7/27` (`5/23` số) | `2 / 6` | `23 / 14` | `27 / 66` | `10.619 / 23.543` | `exp-dev27-3b-c22-proto1/` |
| **Dev-27 (Snapshot v2.0)** | **`qwen2.5:3b`** | **`v0.6`** | **`5/27`** | `6/27` (`4/23` số) | **`0 / 1`** | `22 / 20` | `27 / 70` | `9.059 / 24.147` | `exp-dev27-3b-c22-v06/` |
| Dev-38 (`legacy`) | `qwen2.5:3b` | `v0.5` | `21/38` | `21/38` | `0 / 6` | `17 / 10` | `38 / 67` | `6.857 / 14.658` | `exp-dev38-legacy-3b-c22-proto1/` |
| **Dev-38 (`legacy`)** | **`qwen2.5:3b`** | **`v0.6`** | **`21/38`** | **`21/38`** | **`0 / 0`** | `17 / 16` | `38 / 72` | `7.134 / 14.773` | `exp-dev38-legacy-3b-c22-v06/` |
| Dev-27 (9/9 họ, Snapshot v2.0) | `qwen2.5:7b` | `v0.5` | `3/9` (`2/8` số) | `6/9` (`5/8` số) | `1 / 1` | `5 / 2` | `9 / 17` | `68.327 / 130.484` | `exp-dev27-7b-s9-c22-proto1/` |
| **Dev-27 (9/9 họ, Snapshot v2.0)** | **`qwen2.5:7b`** | **`v0.6`** | **`5/9`** (`5/8` số) | **`7/9`** (`6/8` số, `1/1` clarify) | **`1 / 1`** | **`3 / 1`** | **`9 / 13`** | `77.221 / 105.412` | `exp-dev27-7b-s9-c22-v06/` |

- **Điểm sáng nổi bật của `v0.6`:**
  - **Sai âm thầm giảm về mức tối thiểu trên toàn bộ cả 3 tập:** `3B Dev-27` (`6 → 1`), `3B Dev-38 legacy` (**`6 → 0`**), `7B Dev-27` (`1 / 1`).
  - **`3B Dev-27`:** tăng `first_pass` **`2/27 → 5/27`**, và lần đầu giải đúng **`D414`** (`ROE_total - ROA` theo `pp`) nhờ surgical repair.
  - **`7B Dev-27` (9/9 họ):** tăng `first_pass` **`3/9 → 5/9`** (`5/8` đúng số), `repair` **`6/9 → 7/9` (`77.8%`, `6/8` đúng số)**, giảm lượt gọi repair **`17 → 13`** (`1.44` lượt/câu); **`D401`** tự sửa sạch lỗi trừ kép ở lượt 2 (`equity_total - nci = 31.696.814.706.151`), **`D425`** tự sửa đúng `needs_clarification` ở lượt 2, **`D410`** đúng ngay lượt 1.
  - Hai ca trượt còn lại trên `7B`: `D404` (tính `npat / equity_parent` thay vì `npat_parent / npat`) và `D413` (ghi inline `'lookup [total_assets, FY2023]'` trong `operands`).

---

## 9. Cải thiện vòng `C2.2 v0.7` & `v0.7.1` (Smart Repair, Chuẩn hóa Kỳ Lai `FY` & Siết Ràng buộc `verifier.py`)

### 9.1. Các thay đổi chính (`c22-prompt-0.7`, giữ nguyên `c-exec-2.2-proto.1`)
- **Vòng `v0.7`:**
  - **`schema.py`:** `_HYBRID_FY_RE` + `_canonicalize_period_label()` chuẩn hóa tất định các nhãn kỳ lai không mơ hồ (`FY<YYYY>-12-31`, `FY<YYYY>Q4` → `FY<YYYY>`) trong cả nhóm `C22_EXTRA_METRICS` lẫn `METRICS` chuẩn; vẫn từ chối `FY25`, `FY2024-12`, `FY2024Q2`, `2024-11-29`.
  - **`verifier.py`:** chặn dùng `equity_parent` / `equity_total` trên câu hỏi chỉ hỏi lợi nhuận (`lnst` / `loi nhuan`, không có tín hiệu vốn/VCSH/ROE/bảng cân đối/CĐKKS).
  - **`pipeline.py` & `prompt.py` (`c22-prompt-0.7`):** **Smart repair** — chỉ gửi `[JSON LƯỢT TRƯỚC CỦA BẠN]` (`surgical`) cho lỗi ngữ nghĩa lần đầu (`metric_confusion`, `ownership_scope_conflict`, `unit_mismatch`, `subtraction_direction_mismatch`, `division_direction_mismatch`); chuyển sang `C22_FRESH_REPAIR_TEMPLATE` (lập mới, không chép JSON cũ) cho lỗi cấu trúc/parse (`json_parse`, `plan_parse`, `unused_steps`, `duplicate_operands`, `missing_avg_step`) hoặc khi phát hiện lặp lại JSON/mã lỗi cũ. Đồng thời thay ví dụ 3 (`SYN_Y`) bằng mẫu `npat / avg(total_assets FY2024, FY2023)` và bổ sung ví dụ 1 bước `SYN_M` `liabilities_to_equity` (`times`).
  - **`configs/llm.phase4.ollama7b.json`:** cập nhật `"prompt_version": "c22-prompt-0.7"`.
- **Vòng `v0.7.1` (chỉ tinh chỉnh `verifier.py`, giữ nguyên hoàn toàn `c22-prompt-0.7` để bảo toàn `first_pass`):**
  - `_WHOLE_TO_PARTS` (`npat → {npat_parent}`, `equity_total → {equity_parent, nci}`): chặn chia ngược tổng thể trên bộ phận (`division_direction_mismatch`) khi câu hỏi hỏi `"bao nhiêu phần"` / `"tỷ trọng"` / `"chiếm bao nhiêu"` / `"tỷ lệ"` (bỏ qua khi hỏi `"gấp/bằng bao nhiêu lần"`).
  - `_VND_CUE_RE` (`\b(?:bao nhieu|don vi|theo)\s+vnd\b`): chặn đầu ra khác `VND` khi đề hỏi rõ đơn vị `VND` (`unit_mismatch`), không kích hoạt nhầm trên câu hậu tố `"tiền trả VND, tỷ lệ trả ratio"` của Dev-38.
  - `missing_mentioned_year`: chặn kế hoạch bỏ sót năm được nêu khi câu hỏi nhắc ≥ 2 năm mà không dùng `change="yoy"/"qoq"` hoặc `latest`.
  - Siết thông báo `metric_confusion` cho phép trừ kép `subtract(equity_parent, nci)` trỏ đích danh `step_id` của bước tra `equity_parent` để gợi ý đổi sang `equity_total`.
- **Kiểm thử offline:**
  - `pytest tests/c22 -rs`: **`86 passed in 4.87s`** (bao gồm toàn bộ 65/65 Dev gold plans & test TV2).
  - Bộ hồi quy (`method_c`, `pipelines`, `evaluation`, `test_tv4_dev38`, `test_tv4_phase4`, `test_tv4_blind`): qua **100%** (`Command exited with code 0`, 1 `FutureWarning` sẵn có ở `wide_table.py`).
  - Kiểm tra hồi quy offline trên toàn bộ 27 kế hoạch đạt của `exp-dev38-legacy-3b-c22-v07` (`repair`): **`27/27` vẫn qua sạch (`0` lỗi mới)** — bảo toàn nguyên vẹn kết quả `27/38` trên Dev-38 `legacy`.

### 9.2. So sánh trực tiếp `v0.5` → `v0.6` → `v0.7` → `v0.7.1` (`c-exec-2.2-proto.1`, `seed = 11`)

| Tập & Nguồn | Model | Bản | `first_pass` | `repair` | Sai âm thầm (`fp`/`rep`) | Lỗi thực thi (`fp`/`rep`) | Lượt gọi (`fp`/`rep`) | TB ms/câu (`fp`/`rep`) | Log |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| Dev-27 (Snapshot v2.0) | `qwen2.5:3b` | `v0.5` | `2/27` | `7/27` (`5/23` số) | `2 / 6` | `23 / 14` | `27 / 66` | `10.619 / 23.543` | `exp-dev27-3b-c22-proto1/` |
| Dev-27 (Snapshot v2.0) | `qwen2.5:3b` | `v0.6` | `5/27` | `6/27` (`4/23` số) | `0 / 1` | `22 / 20` | `27 / 70` | `9.059 / 24.147` | `exp-dev27-3b-c22-v06/` |
| Dev-27 (Snapshot v2.0) | `qwen2.5:3b` | `v0.7` | `5/27` (`3/23` số) | `6/27` (`3/23` số) | `1 / 4` | `21 / 16` | `27 / 67` | `10.851 / 27.684` | `exp-dev27-3b-c22-v07/` |
| **Dev-27 (Snapshot v2.0)** | **`qwen2.5:3b`** | **`v0.7.1`** | **`5/27`** (`3/23` số, `2/2` clarify) | **`6/27`** (`3/23` số, `2/2` clarify) | **`1 / 3`** | `21 / 17` | `27 / 67` | `12.855 / 28.625` | `exp-dev27-3b-c22-v071/` |
| Dev-38 (`legacy`) | `qwen2.5:3b` | `v0.5` | `21/38` | `21/38` | `0 / 6` | `17 / 10` | `38 / 67` | `6.857 / 14.658` | `exp-dev38-legacy-3b-c22-proto1/` |
| Dev-38 (`legacy`) | `qwen2.5:3b` | `v0.6` | `21/38` | `21/38` | `0 / 0` | `17 / 16` | `38 / 72` | `7.134 / 14.773` | `exp-dev38-legacy-3b-c22-v06/` |
| **Dev-38 (`legacy`)** | **`qwen2.5:3b`** | **`v0.7` (`v0.7.1` = 27/27 giữ nguyên)** | **`21/38`** | **`27/38` (`71.1%`)** | `1 / 4` | **`16 / 7`** | **`38 / 62`** | **`7.258 / 13.630`** | `exp-dev38-legacy-3b-c22-v07/` |
| Dev-27 (9/9 họ, Snapshot v2.0) | `qwen2.5:7b` | `v0.5` | `3/9` (`2/8` số) | `6/9` (`5/8` số) | `1 / 1` | `5 / 2` | `9 / 17` | `68.327 / 130.484` | `exp-dev27-7b-s9-c22-proto1/` |
| Dev-27 (9/9 họ, Snapshot v2.0) | `qwen2.5:7b` | `v0.6` | `5/9` (`5/8` số) | `7/9` (`6/8` số, `1/1` clarify) | `1 / 1` | `3 / 1` | `9 / 13` | `77.221 / 105.412` | `exp-dev27-7b-s9-c22-v06/` |
| Dev-27 (9/9 họ, Snapshot v2.0) | `qwen2.5:7b` | `v0.7` | `6/9` (`5/8` số, `1/1` clarify) | `6/9` (`5/8` số, `1/1` clarify) | `1 / 2` | `2 / 1` | `9 / 12` | `80.741 / 104.393` | `exp-dev27-7b-s9-c22-v07/` |
| **Dev-27 (9/9 họ, Snapshot v2.0)** | **`qwen2.5:7b`** | **`v0.7.1`** | **`6/9`** (`5/8` số, `1/1` clarify) | **`8/9` (`88.9%`, `7/8` số, `1/1` clarify)** | **`0 / 1`** | **`3 / 0`** | `9 / 13` | **`74.606 / 100.156`** | `exp-dev27-7b-s9-c22-v071/` |

### 9.3. Điểm nổi bật & nút thắt còn lại
- **`7B Dev-27` (9/9 họ) đạt kỷ lục mới `8/9` (`88.9%`) ở `repair` và `6/9` ở `first_pass` (`0` sai âm thầm, `0` lỗi thực thi ở `repair`):**
  - `D413` (`avg(total_assets)`) và `D425` (`clarify`) đúng ngay từ lượt 1 (`1` lượt gọi mỗi câu) cùng `D407`, `D416`, `D419`, `D422`.
  - `D404` bị `division_direction_mismatch` bắt lỗi chia ngược `npat / npat_parent` ở lượt 1 → tự sửa thành `npat_parent / npat` ở lượt 2.
  - `D410` bị `metric_confusion` (`nci`) ở lượt 1 và `unit_mismatch` (`asks_vnd`) ở lượt 2 → tự sửa đúng `npat - npat_parent` (`VND`) ở lượt 3.
  - Duy nhất `D401` còn sai âm thầm: ở lượt 2 mô hình ghép cả 2 gợi ý (vừa đổi `Q1` sang `equity_total` vừa xóa `Q2`/`Q3`).
- **`3B Dev-38 legacy` (`repair`) tăng vọt `21/38 → 27/38` (`+6` câu, `71.1%`):** `liabilities_equity` **`0/6 → 5/6`** (`D2R18`, `D2R22`, `D2R26`, `D2R30`, `D2R34`), `net_margin` **`0/6 → 1/6`** (`D2R21`), lỗi thực thi giảm **`16 → 7`**, lượt gọi LLM giảm **`72 → 62`**.
- **`3B Dev-27` (`v0.7.1`):** giữ `first_pass` **`5/27`** (giải đúng `D413` ngay lượt 1: `D401, D413, D418, D425, D426`), `repair` **`6/27`** (`D407, D409, D413, D418, D425, D426`), sai âm thầm giảm **`4 → 3`** nhờ `missing_mentioned_year` chặn `D411` (bỏ sót năm `2024`).
- **Điểm cần tối ưu tiếp nếu chạy vòng `v0.8`:** làm rõ câu nhắc `D401` theo 1 phương án duy nhất ("CHỈ đổi `equity_parent → equity_total`, GIỮ NGUYÊN bước trừ `nci`"), đồng thời hỗ trợ `3B` trên `roe_parent` (`0/5`) và `net_margin` (`1/6`) của Dev-38 `legacy`.

## 10. Mốc v0.7.1 với 7B trên đủ 27 câu Dev (26/12/2026)

TV3 chạy C2.2 tại `95d6da9` với `qwen2.5:7b` Q4_K_M, Dev-27 `v1.1` và Snapshot v2.0. Lượt chạy dùng chế độ `repair`, seed 11, nhiệt độ 0, context 6.144 token, tối đa 3 lượt gọi mỗi câu và timeout 600 giây mỗi lượt gọi. Bộ chấm đi cùng commit mốc.

| Nhóm | Đúng hành vi | Sai âm thầm | Lỗi thực thi | Giây/câu |
|---|---:|---:|---:|---:|
| 9 câu đã chạy ở mục 9.2 | 8/9 | 1 | 0 | 100,21 |
| 18 câu còn lại | 10/18 | 4 | 4 | 179,29 |
| Toàn bộ Dev-27 | **18/27** | **5** | **4** | **152,93** |

- Đúng số ở 14/23 câu có Gold `ok`. Tổng cộng 45 lượt gọi, mất 4.129,92 giây (68 phút 50 giây).
- Lỗi thực thi gồm `c_language_error` ở D405 và `c22_verification_error` ở D417, D421, D427. Năm ca sai âm thầm là D401, D411, D414, D415 và D420.
- Ngưỡng Dev trong [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md) là đúng ít nhất 19/27 và sai âm thầm tối đa 2/27. Cần chấm lại dự đoán này bằng cùng quy ước chấm sẽ dùng cho v0.8 trước khi so sánh hai bản.
- Kết quả nằm trong `runs/phase4/exp-dev27-7b-full-c22-v071/`. Báo cáo, dự đoán và trace đã được ghi trước khi console Windows báo lỗi mã hóa lúc in báo cáo. Log, dự đoán và trace đều có đủ 27 dòng.

---

## 11. Kết quả `C2.2 v0.8` (lượt 1) với `qwen2.5:7b` trên đủ 27 câu Dev (26/12/2026)

### 11.1. Các thay đổi `v0.8` (`c22-prompt-0.8`, SHA-256 `8e21d2badcd19d84d6d6c8d16e0ce3490ea6a382cdfa7c2690515ba10a0ccb9e`)
- **Thay 2 ví dụ trùng Dev trong [prompt.py](../../src/fin_assistant/c22/prompt.py):** (đã được TV4 xác nhận **không trùng** 36 câu Test):
  1. Ví dụ 7 bước thay cho ví dụ ROA (`D413`): *"Lấy lợi nhuận gộp trừ LNST hợp nhất năm 2024 của SYN_X rồi chia cho tổng tài sản bình quân đầu và cuối năm thì được tỷ lệ bao nhiêu?"*
  2. Ví dụ `bank_nii / npat` (`times`) thay cho ví dụ nợ/vốn (Dev-38): *"Thu nhập lãi thuần quý 4/2024 của ngân hàng SYN_B bằng bao nhiêu lần lợi nhuận sau thuế?"*
- **Cấu hình `7B` ([llm.phase4.ollama7b.json](../../configs/llm.phase4.ollama7b.json)):** `timeout_sec = 600.0`, `max_retries = 0`, `max_repair_calls = 2`, `context_window_tokens = 8192` (TV4 đã đồng ý chốt).
- **Verifier 2 tầng & mở rộng cụm từ ([verifier.py](../../src/fin_assistant/c22/verifier.py)):** tách lỗi mềm (`SOFT_VERIFIER_CODES`, nhắc 1 lần rồi chấp nhận kèm cờ `soft_warnings_accepted`) và lỗi cứng (luôn chặn); nhận thêm phủ định `"bình quân"`, năm liền trước của `pct_change`, miễn xung đột ROE khi so sánh/chia, bắt chia ngược hai ROE (kể cả cách nói `"coi ROE mẹ là một lần thì ROE toàn tập đoàn..."`), cho phép `BS.NCI` đi kèm `subtract(npat, npat_parent)`, gợi ý sửa `D401` 1 hướng duy nhất (`equity_parent → equity_total`, giữ bước trừ `nci`).
- **Lưu vết câu thất bại & nhãn `C2.1`:** [pipeline.py](../../src/fin_assistant/c22/pipeline.py), [runner.py](../../src/fin_assistant/pipelines/runner.py), [run_phase4_c22_eval.py](../../scripts/run_phase4_c22_eval.py) ghi đầy đủ `attempts` ở mọi câu lỗi và xuất đúng `pipeline_name = "C2.1"`.
- **Kiểm thử ngoại tuyến sau khi kiểm `dev27-a.zip` (SHA-256 `af47a66a09abdc7ef454348786bf529643cdaba5477d17e446f9ff795b1183de`):**
  - Chặn nhầm kế hoạch chuẩn trên **bộ A**: `4/27 → 0/27` (sửa `D413`, `D415`, `D421`, `D427`).
  - `probe_c22_paraphrases.py`: **`0/6` gốc, `0/24` diễn đạt khác** chặn nhầm; **`0/6` gốc, `0/24` diễn đạt khác** bỏ lọt; **`0`** ví dụ trùng Dev `≥ 0,80`.
  - `pytest tests/c22 tests/method_c/test_v21_equivalence.py`: **`166 passed in 5.33s`**; bộ test hồi quy toàn dự án qua **100%**.

### 11.2. So sánh `v0.7.1` vs `v0.8` (lượt 1) — `qwen2.5:7b`, đủ 27 câu Dev (`repair`, `seed = 11`)

| Phiên bản & Cách chấm | Tổng đúng | 9 câu cơ bản | 18 câu còn lại | Đúng số (`ok`) | `first_pass` suy ra | Sai âm thầm | Lỗi thực thi | Lượt gọi | Giây/câu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `v0.7.1` (chấm nghiêm ngặt, `ctx = 6144`) | `18/27` | `8/9` | `10/18` | `14/23` | — | `5` | `4` | `45` | `152,93` |
| `v0.7.1` (chấm với `accepted_periods` bộ A) | `18/27` | `8/9` | `10/18` | `14/23` | `13/27` | `5` | `4` | `45` | `152,93` |
| **`v0.8` r1** (chấm nghiêm ngặt, `ctx = 8192`) | **`19/27`** | `7/9` | **`12/18`** | **`15/23`** | — | **`4`** | `4` | `46` | `161,46` |
| **`v0.8` r1** (chấm với `accepted_periods` bộ A) | **`20/27`** | `7/9` | **`13/18`** | **`16/23`** | `13/27` | **`3`** | `4` | `46` | `161,46` |

- **Điểm sáng:** 18 câu khó nhiều bước tăng **`10/18 → 12/18`** (nghiêm ngặt) / **`13/18`** (với `accepted_periods`), dù đã **bỏ hoàn toàn 2 ví dụ trùng Dev**.
  - Các câu mới vượt qua: **`D401`** (tự sửa đúng sau 2 lượt nhờ gợi ý 1 hướng), **`D414`** (`1` lượt), **`D415`** (`3` lượt), **`D417`** (`3` lượt); **`D422`** đúng số (`2023Q4` nằm trong `accepted_periods`); **`D405`** đúng số (`0.9399170834020875`, chỉ ghi `output_period = FY2024` thay vì `FY2025`).
- **7 ca còn trượt ở `v0.8` r1 (nếu tính `accepted_periods`):**
  - **Sai âm thầm (`3`):** `D404` (tính `(npat - npat_parent) / npat = 0.5321`, tức phần CĐKKS thay vì cổ đông mẹ `0.4679` — `verifier` chưa bắt), `D405` (đúng số, `period=FY2024` thay vì `FY2025`), `D411` (`(npat-npat_parent)_2025 / (npat-npat_parent)_2024 = 1.1680` thay vì hiệu chia hiệu `0.1533`).
  - **Lỗi thực thi (`4`):** `D410` (mô hình vẫn tra `nci` và đặt `step_id='output_step'`), `D420` (tự thêm `divide`/`diff_pp` rồi bỏ thừa bước), `D421` (`subtract` thiếu toán hạng ở lượt 3), `D427` (`json_parse` bị cắt/dùng `period='2023'`).
- **Nhận định cổng kiểm định:** đạt ngưỡng đúng hành vi (`19/27` nghiêm ngặt, `20/27` với `accepted_periods`), **nhưng sai âm thầm là `3` (hoặc `4` nghiêm ngặt), còn vượt trần `≤ 2/27`**, và **mới chạy 1 lượt** (chưa đo độ dao động lượt 2, chưa chạy `C2.1`). Chưa đủ điều kiện khóa chạy mù; đã lưu toàn bộ log tại `runs/phase4/exp-dev27-7b-full-c22-v08-r1/`.

---

## 12. Kiểm độc lập `C2.2 v0.8` (lượt 1, commit `6e41af0`) trên **bộ B** (`dev27-b-private.zip`, 26/12/2026)

- **Toàn vẹn đầu vào:** `dev27-b-private.zip` khớp SHA-256 `81628b91e8743e0f059cc261907079418246ce3097028fde1996e0227365bf13`; Snapshot v2.0 khớp.
- **Kiểm `verifier` trên kế hoạch chuẩn bộ B:** **`0/27` chặn nhầm**.
- **Chạy thực tế:** `qwen2.5:7b`, `repair`, `seed = 11`, `ctx = 8192`, `timeout = 600s` (giữ nguyên mã `6e41af0`, chưa sửa `D404`/`D405`). Thời gian `5.001,36 s` (83 phút 21 giây), `52` lượt gọi, TB `185,20 s`/câu.
- **Thư mục log cục bộ:** `runs/phase4/exp-dev27-b-7b-full-c22-v08-r1/` (SHA-256: `eval_summary.json` = `93be7e74…`, `predictions_c2_2_repair_s11.jsonl` = `0a52d05f…`, `per_step_traces_c2_2_repair_s11.jsonl` = `baa34c56…`, `llm_logs_c2_2_repair_s11.jsonl` = `d471b700…`).

### 12.1. Tổng hợp điểm `v0.8` lượt 1: Dev gốc vs bộ B

| Tập & Cách chấm | Tổng đúng | 9 câu cơ bản | 18 câu còn lại | Đúng số (`ok`) | `first_pass` suy ra | Sai âm thầm | Lỗi thực thi | Lượt gọi | Giây/câu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dev-27 gốc (nghiêm ngặt) | `19/27` | `7/9` | `12/18` | `15/23` | — | `4` | `4` | `46` | `161,46` |
| Dev-27 gốc (`accepted_periods`) | `20/27` | `7/9` | `13/18` | `16/23` | `13/27` | `3` | `4` | `46` | `161,46` |
| **Bộ B** (nghiêm ngặt) | **`7/27`** | — | — | `6/23` | — | **`11`** | **`7`** | `52` | `185,20` |
| **Bộ B** (`accepted_periods`) | **`9/27`** | **`5/9`** | **`4/18`** | **`8/23`** | **`7/27`** | **`9`** | **`7`** | `52` | `185,20` |

### 12.2. Kết quả từng câu bộ B (chấm với `accepted_periods`)
- **Đúng (`9/27`):** `D401` (`2` lượt, `2023-12-31`), `D404` (`1` lượt), `D407` (`1` lượt), `D408` (`1` lượt), `D410` (`3` lượt), `D418` (`1` lượt), `D419` (`1` lượt), `D423` (`1` lượt, `2025-12-31`), `D424` (`1` lượt, `missing_data`, `2024Q4`).
- **Sai âm thầm (`9/27`):**
  - `D402`: tính tăng trưởng `equity_total` thay vì `equity_parent` (`-0.0571` vs `-0.0593`, `3` lượt).
  - `D403`: đảo chiều `diff_pp` (`+0.0330` vs `-0.0330`, `1` lượt).
  - `D411`: lấy `(npat_parent - npat)_2025 / (npat_parent - npat)_2024 = 1.1680` thay vì hiệu chia hiệu (`0.1533`, `1` lượt).
  - `D415`: chia nhầm `npat_parent` cho cả `equity_parent` lẫn `total_assets` (`1.5738` vs `1.3006`, `2` lượt).
  - `D420`: tính `equity_2024 - npat_2025 - npat_2025` thay vì `equity_2025 - (equity_2024 + npat_2025)` (`1` lượt).
  - `D421`: tính `(nci - npat)_2023 - (nci - npat)_2022` (`2` lượt).
  - `D422`: **đúng số** `0.2517`, sai `unit='times'` thay vì `ratio` (`1` lượt).
  - `D426`: **do lỗi mềm `ownership_scope_conflict` cho qua ở lượt 2** (`verifier_soft_accepted`) → mô hình tự tính `ok` sai (`2` lượt).
  - `D427`: dùng `equity_parent` tại `2023-06-30` (bán niên) thay vì `2022-12-31` (`1.0107` vs `0.9772`, `2` lượt).
- **Lỗi thực thi (`7/27`):** `D405` (`FY2024-FY2025`), `D406` (`operands` hỏng `']['`/`'100'`), `D409` (`unused_steps`), `D412` (`unused_steps`), `D413` (`2023-01-01` không phải cuối quý), `D414` (`operands` / `roe_ttm`), `D417` (`diff_pp` sai đơn vị / lặp toán hạng).
- **Lỗi khác (`2/27`):** `D416` (`not_meaningful` thay vì `ok` do chia ngược bước `Q4`, `2` lượt), `D425` (**do lỗi mềm `ownership_scope_conflict` cho qua ở lượt 2** → trả `needs_clarification` nhưng thiếu `roe_total`, chỉ còn `['roe_ttm']`).

### 12.3. Kết luận chẩn đoán (rất quan trọng trước khi khóa chạy mù)
- **Tụt rất mạnh khi đổi cách diễn đạt (Dev gốc `20/27` → bộ B `9/27`, giảm `11` câu; sai âm thầm tăng `3 → 9`, lỗi thực thi `4 → 7`):** `qwen2.5:7b` với `C2.2 v0.8` **chưa khái quát hóa tốt** và **KHÔNG đủ điều kiện khóa chạy mù**.
- **Lỗi mềm `ownership_scope_conflict` phản tác dụng trực tiếp trên bộ B:** cả **`D425`** lẫn **`D426`** đều bị `verifier_soft_accepted` thả qua ở lượt 2, làm mất đúng 2 câu hỏi lại (đặc biệt `D426` biến thành sai âm thầm). Khuyến nghị **chuyển `ownership_scope_conflict` về lỗi cứng (hard)** ngay theo đúng quy tắc mục 3 của kế hoạch vòng 2 (`sai âm thầm > 2`).
- Nhìn rộng hơn theo mục 7 [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md) (`< 14/27` trên diễn đạt mới, **giảm rõ 11 câu**): vấn đề gốc là năng lực lập kế hoạch nhiều bước của `qwen2.5:7b` trước câu hỏi diễn đạt mới (`20/27 → 9/27`), chứ không chỉ là `D404`/`D405` trên Dev gốc.

---

## 13. Đối chứng công bằng `C2.1` (`c-prompt-2.1.1`) vs `C2.2 v0.8` trên `qwen2.5:7b` (26/12/2026)

Cùng cấu hình `qwen2.5:7b` Q4_K_M, `repair`, `seed = 11`, `ctx = 8192`, `timeout = 600s`, cùng 7 ví dụ (đã bỏ 2 ví dụ trùng Dev) và cùng Snapshot v2.0.

| Tập | Phương pháp | Nghiêm ngặt | `accepted_periods` | Đúng số (`ok`, acc_p) | 9 câu cơ bản | 18 câu khó | `first_pass` suy ra | Sai âm thầm (acc_p) | Lỗi thực thi | Lượt gọi | Giây/câu |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dev-27 gốc | **`C2.1`** (`v2.1.1`) | `10/27` | `11/27` | `7/23` | `4/9` | `7/18` | `10/27` | `13` | `2` | `34` | **`13,43`** |
| Dev-27 gốc | **`C2.2 v0.8`** r1 | `19/27` | **`20/27`** | **`16/23`** | **`7/9`** | **`13/18`** | **`13/27`** | **`3`** | `4` | `46` | `161,46` |
| **Bộ B** (`private`) | **`C2.1`** (`v2.1.1`) | **`10/27`** | **`11/27`** | **`9/23`** | **`6/9`** | **`5/18`** | **`9/27`** | **`8`** | `7` | `46` | **`18,35`** |
| **Bộ B** (`private`) | **`C2.2 v0.8`** r1 | `7/27` | `9/27` | `8/23` | `5/9` | `4/18` | `7/27` | `9` | `7` | `52` | `185,20` |

### 13.1. Phát hiện chính
- **Trên Dev-27 gốc** (nơi verifier được tinh chỉnh qua nhiều vòng): `C2.2 v0.8` vượt xa `C2.1` (`20/27` vs `11/27`, đúng số `16/23` vs `7/23`, sai âm thầm `3` vs `13`).
- **Trên bộ B (câu diễn đạt mới chưa từng nhìn khi sửa):** **`C2.1` giữ nguyên phong độ (`11/27 → 11/27`, đúng số tăng `7/23 → 9/23`)**, trong khi **`C2.2 v0.8` sụt mất 11 câu (`20/27 → 9/27`, đúng số `16/23 → 8/23`)** và rơi **dưới cả `C2.1`** (`9/27` vs `11/27`, sai âm thầm `9` vs `8`).
- **Tốc độ:** `C2.1` nhanh gấp **~10–12×** `C2.2` (`13–18 s/câu` vs `161–185 s/câu`).
- **Ý nghĩa cho GĐ4:** Đây là bằng chứng rõ ràng về **overfitting vào bộ Dev gốc** khi liên tục tinh chỉnh prompt/verifier `C2.2` trên cùng 27 câu gốc — bộ B đã hoàn thành xuất sắc vai trò kiểm chứng độc lập. Cả hai bản đều **chưa đạt ngưỡng chạy mù** (`≥ 19/27`, `sai âm thầm ≤ 2/27`) trên câu diễn đạt mới.

### 13.2. Gói log bàn giao TV5 (lưu cục bộ tại `runs/phase4/`, không commit lên Git)
- `exp-dev27-7b-full-c22-v08-r1.zip` — SHA-256 `ca94e69a611d997e14e61d4f111a9cf0b178ac46511f9ec0dad779db93f4da81`
- `exp-dev27-b-7b-full-c22-v08-r1.zip` — SHA-256 `36c8bbfa85efc20ca9a51660ab19aba25009a228086632ae84828bde7d69c672`
- `exp-dev27-7b-c21-v211.zip` — SHA-256 `189b546794f891eba737caab817e78da3406ddcd999dd99f1fe52272ff403f34`
- `exp-dev27-b-7b-c21-v211.zip` — SHA-256 `96d382029f6571ba1c385100ffd0ac8e404d76a66055509350a25779a62a1214`

### 13.3. Xác nhận bổ sung runtime của hai lượt C2.1

TV3 đối chiếu dấu thời gian và số lượt gọi trong JSONL với `server.log` của Ollama trên máy Lanh. Ngày 26/12, lượt Dev-27 gốc chạy 17:44:48–17:50:53 với 34 yêu cầu `/api/chat` và lượt Bộ B chạy 17:51:45–18:00:01 với 46 yêu cầu. Cả hai cửa sổ khớp số lượt gọi của runner. Giờ ghi theo UTC+7.

Máy chủ ghi khởi động lúc 23:12:28 ngày 25/12 với **Ollama `0.5.7`**. Lần nạp runner lúc 17:44:48 ngày 26/12 dùng CUDA, context 8.192, batch 512 và blob trọng số `sha256:2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730`. Máy chủ ghi lần nạp kế tiếp lúc 18:58:22. Blob lúc 17:44:48 khớp lớp model trong manifest `qwen2.5:7b` Q4_K_M có thời gian sửa cuối 22:43:00 ngày 19/12. SHA-256 của manifest, cũng là model digest Ollama, là **`845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`**. Phiên bản và digest được xác nhận từ log máy chủ và manifest cục bộ.

## 14. Dev-38 `pdf-candidate` và kiểm cách hỏi UTF-8 (27/12/2026)

TV3 dùng `qwen2.5:7b` Q4_K_M, context 8.192, seed 11, timeout 600 giây mỗi lượt gọi và tối đa ba lượt gọi mỗi câu cho C2.1/C2.2. Bảng dưới là điểm TV3 tái lập bằng `scripts/score_phase4.py`. Bộ B dùng điểm nghiêm ngặt của runner tại `240f623`.

| Tập | Commit | Phương pháp | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi |
|---|---|---|---:|---:|---:|---:|
| Dev-38 `pdf-candidate` | `c777102` | B0 | 38/38 | 38/38 | 0 | 0 |
| Dev-38 `pdf-candidate` | `099e726` | C2.1 repair | 12/38 | 12/38 | 13 | 13 |
| Dev-38 `pdf-candidate` | `099e726` | C2.2 repair | 33/38 | 33/38 | 5 | 0 |
| Dev-27 bộ B | `240f623` | C2.2 repair | 10/27 | 7/23 | 10 | 7 |
| 8 cách hỏi UTF-8 | `240f623` | C2.2 repair | 4/8 | 2/6 | 3 | 0 |

Năm ca sai âm thầm của C2.2 trên Dev-38 đều lệch kỳ (`D2R01`, `D2R03`, `D2R05`, `D2R07`, `D2R09`). Điểm dùng nhãn của `pdf-candidate`. Phê duyệt kỳ mới tại `c777102` chỉ áp dụng cho D414 và D427 của Dev-27. Bản ZIP 8 câu trước đó bị lỗi mã hóa. Bảng này dùng lượt đã tái tạo dữ liệu UTF-8 và kiểm lại từng câu sau khi đóng gói.

Với cùng request và model digest, lượt đối chứng độc lập D414/D418 trên hai máy tái hiện chênh lệch ngay ở phản hồi đầu. Lanh chạy Ollama `0.5.7` với runner CUDA và batch 512. Hiền dùng Ollama `0.40.26`, với batch và microbatch 1.024 trong dòng khởi động được bàn giao. Cả hai dùng context 8.192 và một slot xử lý. Model digest là `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`. Chênh lệch runtime chưa được tách theo từng biến.

Gói bàn giao TV5 lưu trong `runs/phase4/`.

- `linh-dev38-pdf-candidate-7b-099e726.zip` có SHA-256 `bbcf27e2e2b7a694ddd7f5656a156f00aba0e6b72ff8373d12a2974dc0887835`.
- `linh-new-wording-utf8-240f623.zip` có SHA-256 `14ecf563e5221253ff8997b35e1b60f526549a416e0ac46f345be7be59e9866f`.

Kết quả hiện có chưa đủ để khóa chạy mù theo ngưỡng hai lượt Dev-27 và kiểm khái quát hóa trên bộ diễn đạt lại.

## 15. Bằng chứng TV3 cho buổi chốt GĐ4 (27/12/2026)

**Đối chiếu r2 tại `2f13aac`.** TV3 kiểm SHA-256 của hai ZIP và chấm lại bằng cùng một Gold Dev-27 cục bộ có `accepted_periods`. Điểm khớp [biên bản TV5](tv5-gd4-r2-independent-check-20261226.md). Lanh đạt 21/27 đúng hành vi, 17/23 đúng số, 1 sai âm thầm. Hiền đạt 17/27, 14/23, 1 sai âm thầm. Hash Gold cục bộ `15d7f435…` và manifest scorer cục bộ `d09cf986…` khác hai hash TV5 ghi khi kiểm độc lập. Dùng hash của TV5 khi chuẩn bị hồ sơ khóa.

Facts, Wide CSV và system prompt khớp hash. Hai Dev ZIP khác byte nhưng 27 bản ghi câu hỏi giống nhau sau khi đọc JSON, gồm ID, nội dung, ngày hỏi và thứ tự. Hai máy dùng cùng model digest và blob trọng số. Cả 8 câu đổi đúng/sai đã lệch ở phản hồi đầu tiên. Đối chứng D414/D418 dùng hai request giống nhau từng byte và tái hiện lệch ở cả hai câu. Máy Lanh dùng Ollama `0.5.7` và máy Hiền dùng `0.40.26`. Chưa tách ảnh hưởng riêng của phiên bản, runner và các thông số tính toán. Vì vậy không dùng chênh lệch 21 so với 17 làm ước lượng độ dao động trên cùng một cấu hình.

**Kiểm chứng `39f264d`.** TV3 chạy C2.2 với 7B, `repair`, seed 11, context 8.192, timeout 600 giây và tối đa ba lần gọi mỗi câu. Hai tập chạy tuần tự gồm Dev-38 `pdf-candidate` và 27 câu bộ B đã pin SHA-256. Log, dự đoán, trace và bảng chấm được đóng gói theo từng tập. Phát lại ngoại tuyến 24 kế hoạch cuối đọc được của bộ B và 38 của Dev-38 trước đó cho cùng danh sách mã lỗi giữa verifier `099e726` và `39f264d`. Phép phát lại kiểm ảnh hưởng trên kế hoạch đã lưu. Lượt 7B đo đầu ra trên đúng commit vá.

Dev-27 gốc được xếp sau hai lượt trên, dùng `dev-27-v1.1.zip` khi gọi model và Gold từ `dev27-original.zip` để chấm cục bộ với `accepted_periods`. Ba gói chấm độc lập cần chuyển riêng cho TV5. Khi đối chiếu hai môi trường, `/api/ps` sau probe ghi `size_vram=0` trên máy Hiền và 3.441.653.760 byte trên máy Lanh. Đây là thêm một khác biệt runtime bên cạnh phiên bản Ollama và tham số runner. Hai probe chưa cô lập được ảnh hưởng của từng biến.

**Demo M5.** Sau khi chạy `streamlit run scripts/demo_m5_app.py`, có thể chọn CSV đối chiếu nguồn của TV1/TV5 ở thanh bên. Demo nối trang/dòng PDF theo mã báo cáo, mã ô nguồn, mã chứng khoán, giá trị quan sát và đơn vị. Những ô thiếu bằng chứng phù hợp vẫn hiển thị mã và nguồn dữ liệu đã dùng. JSON tải từ demo lưu câu hỏi, phương pháp, kế hoạch offline nếu có, hash Snapshot/cấu hình và thông tin truy vết.

**Cổng Dev để năm người chốt.** So `39f264d` với mốc cùng nguồn và quy tắc kỳ. Với bộ B, chấm lại `240f623` bằng Gold đi kèm cho 13/27 đúng hành vi, 10/23 đúng số và 7 sai âm thầm. Điểm nghiêm ngặt của runner ở bảng trên dùng quy tắc kỳ khác. Với Dev-38, mốc `099e726` là C2.2 33/38, 5 sai âm thầm. Giữ riêng quyết định về các nhãn ROE Dev-38 vì phê duyệt D414/D427 chỉ áp dụng cho Dev-27. Hai lượt r2 trên hai máy chưa đáp ứng yêu cầu hai lượt cùng đạt ngưỡng Dev-27. Kiểm thử phiên giả lập đã xác minh đủ 252 lượt với 180 đầu ra và 72 lỗi kỹ thuật như dự kiến. Chữ ký năm người, hash Gold/scorer đã khóa và quyết định cổng Dev cần được ghi theo [quy trình TV4](tv4-gd4-chay-mu.md) trước phiên thật.






