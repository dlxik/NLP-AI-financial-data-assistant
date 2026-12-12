# Đặc tả Phương pháp B0 (không LLM)

| | |
|---|---|
| **Phiên bản** | v1.0 (Giai đoạn 2); bản đóng băng `b0-1.2` sau tinh chỉnh trên Dev (Giai đoạn 3, mục 8) |
| **Người phụ trách** | TV2 |
| **Mã nguồn** | [`src/fin_assistant/b0/`](../../src/fin_assistant/b0/); test: [`tests/b0/`](../../tests/b0/) |
| **Vai trò trong thí nghiệm** | Baseline quy tắc. So sánh B0 vs LLM trả lời câu hỏi "họ câu nào quy tắc đã đủ" (Đề cương, mục 6.2) |

## 1. Luồng xử lý

```
câu tiếng Việt ──► chuẩn hóa ──► bộ phân tích quy tắc ──► Query ──► bộ thực thi ──► semantic layer ──► câu trả lời
                  (bỏ dấu)      (mã, kỳ, chỉ số, phép)   (JSON)    (query.execute)   (get_metric…)    (kỳ cạnh số, giả định)
```

- **`Query`** ([query.py](../../src/fin_assistant/semantic/query.py)) là ngôn ngữ truy vấn **dùng chung** với phương pháp C. B0 sinh `Query` bằng quy tắc; C (GĐ3) để LLM sinh JSON `c-query-1.0` rồi quy về `Query` ([đặc tả C](phuong-phap-c.md)). Hai phương pháp chạy cùng một bộ thực thi nên chênh lệch kết quả giữa B0 và C chỉ đến từ **khâu hiểu câu**.
- B0 **không chứa công thức tài chính**. Mọi phép tính và quy tắc 4.3–4.4 đều nằm trong semantic layer.

## 2. Chuẩn hóa ([normalize.py](../../src/fin_assistant/b0/normalize.py))

- Chuẩn hóa NFC, chuyển chữ thường, bỏ dấu (đ → d), gộp khoảng trắng. B0 hiểu được cả câu gõ không dấu.
- Một số từ được **bảo vệ trước khi bỏ dấu** để không trùng thuật ngữ: "lại" ≠ "lãi", "tôi"/"tới" ≠ TOI.
- Số theo quy ước Việt Nam: `1.234,5` = 1234,5; `15,5` = 15,5; `1.000` = 1000.

## 3. Các thành phần được tách

Thứ tự tách là cố định. Đoạn đã khớp bị tiêu thụ để mẫu chung không khớp lại phần của mẫu cụ thể.

| Bước | Thành phần | Ví dụ nhận diện |
|---|---|---|
| 1 | **Mã** | Mã viết hoa (`MWG`); mã viết thường chỉ khi cả câu viết thường; tên gọi trong cột `aliases` của bảng công ty ("Th? Gi?i Di ??ng") |
| 2 | **Top-N, nhóm mã** | "top 5", "3 công ty"; "các ngân hàng" → `bank`; "VN30", "công ty nào" → `all` |
| 3 | **Kỳ** | "quý 3/2024", "Q3 2024", "quý III năm 2024", "quý tư", "2024Q3"; "9 tháng đầu năm", "6 tháng", "bán niên", "lũy kế"; "năm 2024"; "4 quý gần nhất", "TTM"; "gần nhất", "hiện nay" |
| 4 | **Điều kiện lọc** | "trên / lớn hơn / vượt", "ít nhất / tối thiểu / từ", "dưới / nhỏ hơn", "tối đa / không quá" + số + đơn vị (%, tỷ, nghìn tỷ, triệu, lần); "… nào … âm/dương" |
| 5 | **So sánh thời gian** | "so với quý trước", "QoQ"; "so với cùng kỳ", "YoY"; "tăng trưởng", "tăng bao nhiêu", "thay đổi"; "điểm phần trăm" |
| 6 | **Chỉ số** | Từ vựng trong [lexicon.py](../../src/fin_assistant/b0/lexicon.py), ánh xạ vào 14 chỉ số (mục 4) |
| 7 | **Xếp hạng** | "cao nhất / lớn nhất / dẫn đầu", "thấp nhất / nhỏ nhất", "xếp hạng / sắp xếp" |

**Ghép thành truy vấn:**
- Có điều kiện lọc → `screen`. Có từ xếp hạng hoặc top-N → `rank`. Còn lại → `lookup`.
- "Q3/2024 so với Q3/2023" được quy về `yoy`; "Q3/2024 so với Q2/2024" quy về `qoq`.
- `rank`/`screen` không nêu mã → xét toàn bộ danh mục (có ghi giả định).

## 4. Ánh xạ kỳ theo loại chỉ số

| Câu hỏi | Chỉ số flow (doanh thu, LN…) | Tỷ số flow (biên LN) | ROE/ROA (TTM) | Số dư (tài sản, nợ, VCSH) / nợ/VCSH |
|---|---|---|---|---|
| "quý 3/2024" | quý đơn lẻ Q3/2024 | quý Q3/2024 | TTM đến Q3/2024 (giả định) | cuối Q3/2024 |
| "9 tháng 2024", "lũy kế" | `ytd` @Q3 | `ytd` @Q3 | **từ chối** (chỉ có TTM) | cuối Q3 (giả định) |
| "năm 2024" | `ytd` @Q4 = cả năm (giả định) | `ytd` @Q4 | TTM @Q4 = ROE năm (giả định) | cuối năm (giả định) |
| "4 quý gần nhất" | `ttm` | `ttm` | TTM | **từ chối** |
| không nêu kỳ | kỳ gần nhất tại ngày hỏi (giả định) | ← | ← | ← |
| "quý 3" không nêu năm | quý 3 gần nhất đã công bố tại ngày hỏi (giả định) | ← | ← | ← |

**Phép so sánh:**
- Với chỉ số tiền tệ: % tăng trưởng (`yoy`, `qoq`).
- Với chỉ số tỷ lệ: luôn tính **chênh lệch điểm %** (`yoy_pp`). Nếu câu hỏi nói "%" thì B0 ghi giả định "hiểu là điểm phần trăm".
- Lũy kế chỉ so sánh với cùng kỳ năm trước.

## 5. Câu mơ hồ: 2 chính sách (phục vụ RQ3)

`B0System(store, policy=...)`:

| Cụm từ | `policy="default"` (mặc định công khai) | `policy="clarify"` (hỏi lại 1 lượt) |
|---|---|---|
| "lợi nhuận", "lãi" | LNST cổ đông mẹ + ghi giả định | Hỏi: LNST mẹ / LNST toàn bộ / LN gộp |
| "biên lợi nhuận" (không nói gộp/ròng) | **Hỏi làm rõ** (không có mặc định hợp lý) | Hỏi làm rõ |
| "ROE" (không nêu cơ sở) | `roe_ttm` (cổ đông mẹ) + ghi giả định | *(không hỏi; nghĩa thông dụng)* |
| "ROE" nêu cơ sở tổng / gồm lợi ích không kiểm soát | `roe_total` + ghi giả định | `roe_total` |
| "ROE" nêu cả cơ sở mẹ lẫn cơ sở tổng | **Hỏi làm rõ** `roe_ttm` · `roe_total` | Hỏi làm rõ |
| "doanh thu" của **ngân hàng** | **Hỏi làm rõ** (R9, do thư viện xử lý) | Hỏi làm rõ |
| "doanh thu" (phi tài chính) | Doanh thu thuần + ghi giả định | *(không hỏi; mơ hồ mức thấp)* |
| "nợ", "hệ số nợ", "đòn bẩy" | Nợ phải trả/VCSH + ghi "không phải nợ vay" | *(không hỏi)* |
| Không nêu kỳ / không nêu năm / "tăng trưởng" không nêu gốc | Kỳ gần nhất / năm gần nhất / YoY + ghi giả định | *(không hỏi)* |

Giả định luôn nằm trong `B0Answer.assumptions` và được in ở dòng "Giả định: …" của câu trả lời.

## 6. B0 từ chối (không đoán)

Các trường hợp sau trả `not_applicable` kèm `reason`:
- **Chỉ số ngoài danh mục:** EPS, EBITDA, LNTT, doanh thu tài chính, dòng tiền, P/E, nợ xấu, nợ vay…
- **Nhiều chỉ số trong một câu:** "doanh thu và lợi nhuận".
- **Không xác định được mã** (câu `lookup` không có mã hay nhóm mã), hoặc **không nhận diện được chỉ số**.
- **Hai kỳ không quy được về YoY/QoQ**, lũy kế so với quý trước, ROE "9 tháng", số dư "4 quý gần nhất".
- **Phép so sánh trên nợ/VCSH** (chưa hỗ trợ ở v1.0).
- **Chênh lệch tuyệt đối bằng tiền** ("tăng bao nhiêu VND/tỷ so với…"). B0 từ chối chứ không trả % thay vào, vì trả % ở đây là lỗi âm thầm.
- **Mã viết hoa ngoài dữ liệu** (vd `XYZ`): được giữ lại để thư viện trả `out_of_scope_ticker`.

Các câu B0 từ chối được tính vào **tỷ lệ không trả lời** (giảm A/N), không tính là sai. Đây đúng là tình huống thước đo 4 đại lượng được thiết kế để phản ánh.

## 7. Đầu ra (`B0Answer.to_dict()`)

```json
{
  "method": "B0",
  "question": "…", "question_date": "2025-02-15",
  "status": "ok | missing_data | not_meaningful | needs_clarification | not_applicable | empty_valid",
  "interpretation": "Chỉ số: … · Đối tượng: … · Kỳ: … (tính tới ngày hỏi …) · Phép: …",
  "assumptions": ["…"], "candidates": ["bank_nii", "…"], "reason": null,
  "query":  { "op": "lookup", "metric": "net_revenue", "tickers": ["MWG"], "period": "2024Q3", "transform": "yoy", "…": "…" },
  "result": { "…": "MetricResult.to_dict() hoặc MultiResult.to_dict(), có inputs[*].source_ref" },
  "text": "Tăng trưởng doanh thu thuần so với cùng kỳ Q3/2024 của MWG: 25,00%\nGiả định: …\nThông tin chỉ nhằm mục đích tham khảo…"
}
```

### 7.1. Đầu ra chuẩn hóa cho chấm chung (`PipelineOutput`, Output Contract v0.1)

`fin_assistant.b0.answer_contract(system, question, question_id=..., question_date=...)` (hoặc `to_pipeline_output(answer, ...)`) đổi `B0Answer` sang `PipelineOutput` của TV3. Hàm chỉ đổi **hình thức**, không tính lại số. Kết quả qua được `validate_output_contract` và bộ chấm TV5 đọc trực tiếp.

| Trường | Quy tắc |
|---|---|
| `pipeline` | `"B0"`. `execution_meta`: `model="rule-based"`, `model_version="b0-1.2"`, `num_llm_calls=0`, có `latency_ms` |
| `metric` | Chỉ số gốc + phép so sánh: `net_revenue`, `net_revenue_yoy`, `gross_margin_yoy_pp`, `roe_total`. **Cửa sổ không nằm trong tên** mà chuyển sang `period`. Câu không dựng được truy vấn → `"unresolved"` |
| `period` | Quý `2024Q4` · lũy kế cả năm `FY2024` · lũy kế n tháng `9M2024` · TTM/ROE/ROA `TTM@2024-12-31` · số dư `2024-12-31` (giống quy ước kỳ của `benchmark/phase1/evaluation/gold.json`) |
| `answer_type` | `single` (một mã, **hoặc xếp hạng top-1**: "mã nào lớn nhất?" → trả mã đứng đầu, bảng xếp hạng đầy đủ để ở `details.rank`) · `table` (nhiều mã, top-N, lọc, kể cả `empty_valid`) · `action` (không trả số) |
| `inputs[*].period` | Ô lũy kế `FY2024`, ô quý `2024Q4`, ô số dư `2024-12-31` |
| `warnings[*].period` | Cảnh báo về số dư → ngày cuối kỳ. Cảnh báo **thiếu ô** (`missing_input`, `not_yet_published`) → nhãn của ô đó (quý/ngày). Cảnh báo cấp phép tính (`bank_no_net_revenue`, `non_positive_base`…) → nhãn theo cửa sổ của câu hỏi (`FY2024`) |
| `warnings` | Chỉ gồm 16 mã của contract. Mã nội bộ của lớp hiểu câu (`assumption`, `ambiguous_question`, `unsupported_query`) chuyển sang `details.b0_internal_warnings` |
| `candidates` | `bank_nii` → `net_interest_income`, `bank_toi` → `total_operating_income` (từ vựng khoản mục của TV1, theo đề xuất token trong `benchmark/phase1/evaluation/README.md`). Các mã khác giữ nguyên |
| `interpreted_query.assumptions` | Giả định công khai của B0. `message` = câu trả lời tiếng Việt có dòng "Giả định" |
| `details` | `question`, `interpretation`, `query`, `reason`, `internal_metric`/`internal_period` (nhãn nội bộ để truy vết), `rank`, `fixture_id` |

Bảng nhãn nằm ở [`semantic/labels.py`](../../src/fin_assistant/semantic/labels.py) để phương pháp C dùng lại. Quy ước nhãn kỳ, token ứng viên và "top-1 → single" là **đề xuất của TV2** để TV3/TV5 chốt, chưa phải hợp đồng đóng băng.

### 7.2. Chạy pilot trên dữ liệu TV1

```powershell
$env:PYTHONPATH='src'
python scripts/run_b0_pilot.py                 # policy default; ghi runs/b0_pilot/ (không commit)
python scripts/run_b0_pilot.py --policy clarify
```

Luồng chạy: `source_cells.json` → `fact_financials` (TV1) → `semantic_adapter` → `FactStore`, sau đó B0 → `PipelineOutput` → bộ chấm TV5. Store được dựng riêng theo fixture của từng câu (`build_pilot_store(fixture_id)`); ví dụ P28 dùng `withhold_mwg_opening_equity`, fixture này che ô VCSH đầu kỳ của MWG. Gold chỉ được đọc **sau khi** đã có dự đoán, và chỉ để chấm.

## 8. Tinh chỉnh trên Dev và đóng băng `b0-1.2` (Giai đoạn 3)

Tập dùng là Dev công khai GĐ2, gồm 58 câu: 20 câu bảng giả lập và 38 câu số thật của 5 mã. Dev Gold chỉ dùng để chấm. Chạy lại bằng `python scripts/run_tv2_dev.py` (Bộ chấm v1.1 của TV5, theo họ câu):

| B0 | N | A (trả lời) | W (sai trong câu đã trả lời) | Hành vi đúng | Hỏi lại thừa |
|---|---|---|---|---|---|
| Trước tinh chỉnh (`main` `f2384f0`) | 58 | — | 2 | 44 | — |
| **Sau, đóng băng `b0-1.2`** | 58 | 47 | **0** | **55** | 2 |

Mỗi thay đổi sửa một lỗi Dev đã quan sát và có test trong [`tests/b0/test_dev_tuning_gd3.py`](../../tests/b0/test_dev_tuning_gd3.py):

1. **Mã giả lập có gạch dưới.** `SYN_A` từng bị tách thành `SYN` + `A`. `TICKER_RE` nay nhận hậu tố `_X`.
2. **Mệnh đề chặn không phải điều kiện lọc** (D210). Mệnh đề "chặn/dừng/bỏ qua khi …" bị bỏ khỏi phân tích và ghi vào `trace.guard_clauses`.
3. **"Riêng quý" thắng từ "lũy kế" chung chung** (D217, trước đây là lỗi âm thầm). Tháng ghi rõ hay bán niên vẫn thắng, nên pilot P30 không bị hồi quy.
4. **Ngày cuối quý là quý.** 31/03, 30/06 và 30/09 được đọc thành quý tương ứng. Ngày không phải cuối quý thì B0 từ chối trả lời.
5. **Chủ đề hỏi lại ROE cấu hình được.** Mặc định là `roe_ttm`, hỏi lại về kỳ (D213). Pilot P22 giữ `roe_total` qua `B0System(..., roe_clarification_metric="roe_total")`.
6. **Thư viện chỉ số.** `ratio_ttm` gắn cảnh báo `negative_equity` / `non_positive_base` cho **từng** điểm vốn chủ ≤ 0 (D210).
7. **Dùng chung đường thực thi.** `answer_from_query(...)` dùng chung cho B0, C và bộ chạy chẩn đoán.

Ba câu còn sai:

- **D203.** Hỏi % thay đổi tương đối của "biên lợi nhuận". B0 hỏi lại gộp hay ròng; thư viện không có phép "% thay đổi của tỷ lệ".
- **D204.** Hỏi "biên lợi nhuận" chung chung. B0 hỏi lại; Gold dùng `margin_yoy_pp` (không có trong danh mục) với thang điểm % là 5.
- **D217.** Bảng chỉ có lũy kế 6 tháng và 9 tháng. B0 trả `missing_data`. Theo đặc tả T6, quy đổi YTD→Q là việc của ETL TV1.

**Đóng băng.** `B0_VERSION = "b0-1.2"`. Lệnh `python scripts/freeze_tv2.py` dựng gói zip tất định cùng manifest SHA-256 cho config GĐ3 (đặc tả C, mục 6). Runner GĐ3 dùng `B0System(store, policy="default")`.

## 9. Giới hạn đã biết

- Mỗi câu chỉ có một chỉ số và một phép toán. Không hỗ trợ câu ghép ("doanh thu tăng nhưng lợi nhuận giảm?") và không hỗ trợ hội thoại nhiều lượt.
- Từ vựng là danh sách đóng, nên cách diễn đạt nằm ngoài danh sách sẽ bị từ chối. Cần bổ sung dựa trên **tập Dev** (không dùng tập Test) và ghi nhật ký thay đổi từ vựng.
- Tên công ty chỉ nhận diện được khi TV1 cung cấp cột `aliases` trong bảng công ty.
- Ngưỡng lọc không có đơn vị được hiểu theo đơn vị của chỉ số (%, tỷ đồng, lần) và có ghi giả định. Cách đoán này có thể sai với câu viết tắt lạ.
