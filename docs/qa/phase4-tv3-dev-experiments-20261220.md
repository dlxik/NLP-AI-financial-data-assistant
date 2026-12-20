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

