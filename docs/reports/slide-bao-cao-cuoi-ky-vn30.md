# Nội dung Slide Báo cáo Cuối kỳ (13 Slides — Trọng tâm Kỹ thuật)

> **Cơ sở số liệu:** Báo cáo kỹ thuật cuối kỳ (`overleaf_report_nlp_vn30.zip`) & nhánh `main` tại `122ed00` (mã chạy chốt `f112091`).
> **Phong cách trình bày:** Ngắn gọn, trực quan, tập trung vào kiến trúc kỹ thuật, số liệu đối chứng và bài học phương pháp luận.

---

## Slide 1 · Trang bìa
**Tiêu đề:** Trợ lý Hỏi Đáp Dữ liệu Tài chính Tiếng Việt trên Báo cáo Tài chính VN30  
**Phụ đề:** Lớp ngữ nghĩa tài chính, kiểm soát sai âm thầm, đối chứng kiến trúc LLM và truy vết nguồn dữ liệu  

- **Đơn vị:** Viện Trí tuệ Nhân tạo — Trường Đại học Công nghệ — ĐHQGHN
- **Học phần:** Xử lý ngôn ngữ tự nhiên · Tháng 12/2026
- **Nhóm thực hiện (5 vai trò tách biệt):**
  - Lê Hồng Phương Chi (`24022270` · TV1: Data & ETL)
  - Nguyễn Thị Thu Cúc (`24022273` · TV2: Semantic Layer, B0 & C)
  - Nguyễn Thị Lan Anh (`24022256` · TV3: LLM Pipeline, Sandbox & Demo M5)
  - Nguyễn Thị Hiền (`24022321` · TV4: Benchmark & Test Keeper)
  - Linh (`24022387` · TV5: Evaluation, QA & Auditor)

---

## Slide 2 · Bài toán & Bốn "bẫy kỹ thuật" gây sai âm thầm
**Thông điệp chính:** Thách thức lớn nhất của QA tài chính không phải trả lời trôi chảy, mà là chống **sai âm thầm** (*con số trông hợp lý nhưng sai bản chất và không cảnh báo*).

1. **Bẫy đơn vị (`%` vs `pp` vs `times`):** Biên LN tăng từ 20% → 25% là `+5 pp` (`0,05`), khác với tăng tương đối `+25%` (`0,25`); "gấp mấy lần" phải dùng `times`.
2. **Bẫy kỳ báo cáo (`Q` vs `YTD` vs `FY`):** Doanh thu riêng `Q3` khác lũy kế `9M`; số dư cuối năm (`2024Q4`) khác dòng phát sinh cả năm (`FY2024`).
3. **Bẫy ngành & phạm vi sở hữu:** Ngân hàng không có "Doanh thu thuần" (phải hỏi làm rõ `NII` vs `TOI`); ROE cổ đông mẹ (`roe_ttm`) khác ROE toàn tập đoàn (`roe_total`); vốn âm / mẫu số 0 phải báo `not_meaningful`.
4. **Bẫy phiên bản báo cáo (`report_version`):** Cùng công thức đúng nhưng chạy trên báo cáo quý gốc vs kiểm toán/trình bày lại sẽ ra số khác nhau.

> *Ghi chú trình bày:* Nhấn mạnh mục tiêu cốt lõi là so sánh có kiểm soát các kiến trúc (quy tắc, LLM viết code, LLM lập kế hoạch JSON) dưới cùng một thước đo sai âm thầm.

---

## Slide 3 · Kiến trúc hệ thống 5 tầng & Cơ chế tách biệt 5 vai
**Thông điệp chính:** Mọi phương pháp dùng chung Snapshot khóa và Hợp đồng đầu ra để cô lập từng nguồn lỗi.

```
[Câu hỏi tiếng Việt + Ngày hỏi as_of_date]
        │
        ├──► B0 (Quy tắc đóng băng b0-1.2) ──────────────────────┐
        ├──► A / B (LLM sinh Pandas / gọi hàm) ──► Sandbox cô lập├──► Semantic Layer v1.0
        └──► C1 / C2.1 / C2.2 (LLM JSON + Verifier 2 tầng) ──────┘      (14+2 chỉ số, R1–R14, T1–T8)
                                                                                 │
                                                                         Snapshot VN30
                                                                     (long 9.578 / wide 868)
                                                                                 │
                              ┌──────────────────────────────────────────────────┴────────────────────┐
                              ▼                                                                       ▼
                Hợp đồng đầu ra (6 trạng thái)                                        Demo M5 (Streamlit)
                + Bộ chấm 4 đại lượng & Bootstrap                                     + Truy vết trang/dòng PDF
```

- **Ba cặp đối chứng khoa học:** `B0 vs C` (cô lập hiểu câu), `A vs B` (đo tác dụng Lớp ngữ nghĩa), `B vs C / C2.1 vs C2.2` (đánh đổi linh hoạt vs kiểm soát trước thực thi).
- **Tách vai chống rò rỉ:** Người viết hàm (TV2) ≠ Người giữ Test & tính Gold (TV4) ≠ Người tối ưu LLM (TV3) ≠ Người chấm độc lập (TV5).

---

## Slide 4 · Kho dữ liệu VN30 & Kiểm toán nguồn (TV1 + TV5)
**Thông điệp chính:** Dữ liệu sạch có khóa toàn vẹn SHA-256 và đối chiếu trực tiếp xuống báo cáo PDF gốc.

| Phiên bản | Quy mô | Vai trò & Toàn vẹn (SHA-256) |
|---|---|---|
| **Snapshot v1.0** | 26 mã VN30 (15 phi TC, 11 NH), 2020Q1–2026Q3 | 9.582 dòng long / 858 wide (`f883d64e…`) — khóa cho GĐ3 |
| **Snapshot v2.0** | 9.578 dòng long / 868 wide | `9e299c28…` — cách ly (quarantine) 3 ô lỗi audit, dùng cho GĐ4 |
| **Snapshot v3.0** | 9.801 dòng thô (B1) / 10.429 DuckDB (D) | `c0b85a81…` — kiểm tích hợp cho 2 thí nghiệm phụ B1 & D |

- **Schema `fact_financials`:** Giá trị nguyên `int64` (VND), khóa tổ hợp `(ticker, period, item_code, scope, report_version, as_of_date)`, truy vết `derived_from` và `source_report_id`.
- **Kiểm toán 100 mẫu phân tầng:** `95/100` khớp ban đầu → **`96/100` đạt** sau phụ lục giải trình (100% có `pdf_page`, 4 ca ngoại lệ công khai).
- **Hồ sơ 52 báo cáo nguồn (GĐ4):** **`52/52` report ID verified** (38 PDF unique có hash); chốt minh bạch `H416` (`accepted_with_evidence`) và `H432` (`CTG FY2022` gắn cờ `source_unverified`).

---

## Slide 5 · Lớp ngữ nghĩa (Semantic Layer v1.0) & B0 đóng băng (TV2)
**Thông điệp chính:** Đưa toàn bộ nghiệp vụ kế toán Việt Nam ra khỏi LLM, đóng gói thành thư viện tất định có kiểm thử.

- **Danh mục 3 lớp (`semantic_schema_audit_v1`):**
  - 12 khoản mục gốc (`BS.*`, `IS.*`),
  - **14 chỉ số chính thức** + 2 chỉ số phụ (`bank_interest_income`, `roe_total`),
  - Phép biến đổi cửa sổ/so sánh (`q`, `ytd`, `ttm`, `yoy`, `qoq`, `_pp`, `_delta`).
- **Hệ quy tắc số liệu khó (R1–R14, T1–T8):** Ngưỡng mẫu gần 0 ($10^9$ VND), bình quân 2 điểm bắt buộc cho ROE/ROA (cấm lấy số cuối kỳ thay thế), chặn thay thế "doanh thu thuần" ngân hàng (R9), lọc `as_of_date <= question_date`.
- **Truy vết tự động:** Mọi hàm `get_metric()` trả kèm công thức tiếng Việt và danh sách ô nguồn (`item_code`, `period`, `value`, `source_ref`, `source_report_id`).
- **Cô lập B0 đóng băng (`scripts/b0_frozen.py`):** Chạy `b0-1.2.zip` (`1c20a9fa…`) ở tiến trình con độc lập (`-E -P`), kiểm cứng SHA-256 và chặn nạp nhầm `src/fin_assistant`; bắt buộc qua `--b0-zip` trong runner phiên mù.

---

## Slide 6 · Benchmark, Output Contract & Bộ chấm 4 đại lượng (TV4 + TV5)
**Thông điệp chính:** Đánh giá hành vi toàn diện trên mẫu số đầy đủ, phân biệt rõ *trả sai*, *hỏi thừa*, *báo thiếu* và *lỗi kỹ thuật*.

- **Bộ Benchmark phân tầng (chống rò rỉ):**
  - 30 Pilot · 38 Dev-38 · 42 Test GĐ3 (**Cohen's $\kappa = 0,8843$**) · 27 Dev-27 GĐ4 (+ 4 bộ diễn đạt A/B/C/D) · 36 câu giữ riêng GĐ4 (TV4–TV5 khớp 36/36 nhãn, 30/30 số).
- **Output Contract (6 trạng thái bắt buộc):** `ok` · `empty_valid` · `missing_data` · `not_meaningful` · `needs_clarification` · `not_applicable`. Loại bỏ hoàn toàn cảnh báo chung chung không nêu mã/kỳ/ô.
- **4 đại lượng bắt buộc trên mẫu số toàn phần $N$:**
  - Tỷ lệ trả lời ($A/N$) · Sai trong đã trả lời ($W/A$) · Đúng toàn bộ ($(A-W)/N$) · **Sai âm thầm ($S_{\text{silent}}/N$)**.
- **Kiểm định thống kê & độ bền:** Đã qua bài *"tấn công bộ chấm"* (4 kịch bản giả lập gian lận); ước lượng chênh lệch bằng **Bootstrap 2.000 lần theo cụm họ câu** (không gộp 3 seed thành mẫu độc lập).

---

## Slide 7 · Kết quả Test mù GĐ3 (798 lượt, 42 câu ghép): Bùng nổ sai âm thầm
**Thông điệp chính:** Cho LLM tự sửa lỗi lập trình Python giúp chạy ra số nhiều hơn, nhưng làm **sai âm thầm tăng vọt lên 95,2%**.

*(Mô hình `qwen2.5:3b`, 3 seed `11/22/33`, Snapshot v1.0, `Scorer v1.2`)*

| Hệ thống & Chế độ | Tỷ lệ trả lời ($A/N$) | Sai trong đã trả lời ($W/A$) | Đúng toàn bộ | **Sai âm thầm / $N$** |
|---|---:|---:|---:|---:|
| **B0** · lần đầu | 14,3% | 100% | **0%** | 14,3% |
| **A** · lần đầu | 23,8% | 100% | **0%** | 23,8% |
| **A · được sửa** | **95,2%** | 100% | **0%** | **95,2%** |
| **B** · lần đầu / được sửa | 0% / 2,4% | N/A / 100% | **0%** | 0% / 2,4% |
| **C1** · lần đầu / được sửa | 14,3% / 14,3% | 100% | **0%** | 14,3% / 14,3% |

- **Nhánh A (LLM + Pandas):** Sandbox v1.0 vượt qua **12/12 ca kiểm thử bảo mật**, nhưng vòng sửa lỗi kỹ thuật chỉ vá cú pháp Python, khiến 40/42 câu chạy ra con số sai bản chất tài chính.
- **Nhánh B:** Mô hình 3B nghẽn ở giao diện gọi thư viện + viết logic ghép (`0% → 2,4%`).
- **Nhánh C1:** An toàn hơn A (`14,3%` vs `95,2%` sai âm thầm) nhờ dừng báo `unsupported` ở `108/126` lượt — nhưng độ phủ quá thấp.

---

## Slide 8 · Chẩn đoán 3 nguyên nhân gốc từ 16 ca lỗi mẫu GĐ3
**Thông điệp chính:** Muốn tăng độ đúng thực sự phải giải quyết đồng thời **ngôn ngữ truy vấn**, **phiên bản dữ liệu** và **ngữ cảnh hỏi lại**.

1. **Giới hạn biểu đạt của `C1` (`c-query-1.0`):**
   - Thử viết truy vấn chuẩn bằng tay trên 27 câu ghép GĐ4: **20/27 câu không biểu đạt được** (ghép 2 chỉ tiêu cùng kỳ, cộng dồn nhiều năm, biến động đại lượng tự ghép, so sánh 2 chỉ số dẫn xuất) vì thiếu bước trung gian.
2. **Lệch phiên bản báo cáo nguồn (14 ca số học chẩn đoán):**
   - Tính trực tiếp từ ô nguồn niêm phong: khớp Gold **14/14**.
   - Chạy đúng công thức đó trên Snapshot v1.0: chỉ khớp **6/14** (7 lệch phiên bản, 1 thiếu ô).
3. **Đánh mất ngữ cảnh khi hỏi lại (2 ca ROE):**
   - `C1` đưa đúng 2 lựa chọn ROE nhưng làm mất `ticker` và `period` theo yêu cầu Output Contract.

> *Chuyển tiếp sang GĐ4:* Giữ nguyên điểm GĐ3 đã niêm phong → chuyển Snapshot v2.0 + nâng mô hình lên `qwen2.5:7b` + thiết kế kiến trúc kế hoạch nhiều bước có kiểm chứng **C2.2**.

---

## Slide 9 · Kiến trúc GĐ4: C2.2 Sub-query Plan & Verifier 2 tầng (TV2 + TV3)
**Thông điệp chính:** Biến JSON hợp lệ cú pháp thành **kế hoạch hợp lệ nghiệp vụ** trước khi tính toán.

```
Câu hỏi ─► LLM (7B) ─► JSON { decomposition + plan (Q1..Qk) }
                             │
                             ▼
                    [1. Parser đồ thị & kỳ] ──► Lỗi cú pháp/kỳ ──► Repair (giữ JSON cũ ở lượt 1)
                             │
                             ▼
                    [2. Verifier 2 tầng]
                      • Lỗi CỨNG (chặn tuyệt đối): nhầm BS.NCI vs LNST NCI, sai mẫu số cuối năm/bình quân,
                        đảo chiều chia ROE, xung đột phạm vi ROE chưa hỏi lại, sai đơn vị VND/pp/times
                      • Tín hiệu MỀM: nhắc 1 lần trong repair, ghi cờ audit nếu giữ nguyên
                             │
                             ▼
                    [3. Executor tất định trên FactStore] ─► Số + Công thức + Trace + Ô nguồn
```

- **Kiểm chứng ngoại tuyến tại `f112091`:** **81/81 kế hoạch chuẩn** (27 câu × 3 bộ gốc/B/C) đạt 100%; bộ kiểm thử toàn dự án đạt **991/991 test**.

---

## Slide 10 · Kết quả kiểm định GĐ4 tại `f112091`: Dev-27 & Đối chứng
**Thông điệp chính:** Trên Dev-27 gốc, `C2.2` đạt **21/27 đúng hành vi, 0 sai âm thầm**, vượt trội hoàn toàn `C2.1` và `B0`.

*(Chấm độc lập TV5 tại `aa133f2` · `qwen2.5:7b`, seed 11, Snapshot v2.0, `accepted_periods`)*

| Hệ thống & Phiên bản | Chế độ | Đúng hành vi | Đúng số (`ok`) | **Sai âm thầm** | Lỗi thực thi |
|---|---|---:|---:|---:|---:|
| `B0` (`main` / đóng băng) | `first_pass` | 2/27 | 2/23 | 9/27 | 0 |
| `C2.1` (`v2.1.1`) | `repair` | 11/27 | 7/23 | 13/27 | 2 |
| `C2.2` (`v0.7.1`, `ctx=6144`) | `repair` | 18/27 | 14/23 | 5/27 | 4 |
| `C2.2` (`v0.8` r1) | `repair` | 20/27 | 16/23 | 3/27 | 4 |
| **`C2.2` (`f112091`, cả 2 lượt)** | **`repair`** | **21/27** | **17/23** | **0/27** | **6** |
| `C2.2` (`f112091`, suy ra) | `first_pass` | 13/27 | 10/23 | 0/27 | — |

- **Ổn định tuyệt đối:** 2 lượt độc lập trên cùng máy trùng nhau từng byte (`decisions.jsonl` SHA-256 `40a1cef8…`, dao động = 0).
- **Vượt trội có ý nghĩa thống kê (Bootstrap 95% theo 9 họ):** `C2.2 − C2.1` tăng đúng số từ **+18 đến +68 điểm %** và giảm sai âm thầm từ **−70 đến −26 điểm %**.

---

## Slide 11 · Khái quát hóa diễn đạt (Bộ B → C → D) & Hồi quy Dev-38
**Thông điệp chính:** Khắc phục tình trạng quá khớp Dev gốc; đạt ngưỡng cổng Dev trên **Bộ D chưa từng lộ**.

- **Tiến trình khái quát hóa (27 câu đổi hoàn toàn cách hỏi tiếng Việt):**
  - Bộ B (`v0.8` r1): `9/27` (`9` sw) — tụt mạnh do overfit & lỗi mềm ROE thả qua `D425/D426`.
  - Bộ B (`39f264d`): `13/27` (`7` sw) → Bộ C (`f7a601c`): `16/27` (`2` sw).
  - **Bộ D mới chưa lộ (`f112091`, độ giống tối đa `0,680`):** **`19/27` đúng hành vi, `15/23` đúng số, `2/27` sai âm thầm** (chỉ giảm đúng 2 câu so với gốc `21/27` → **Đạt ngưỡng cổng Dev!**; đối chứng `B0` đóng băng trên Bộ D chỉ đạt `3/27`, `7` sw).
- **Hồi quy Dev-38 (`pdf-candidate`, `f112091`):**
  - Gold lịch sử: **33/38** (`0` lỗi thực thi; vượt xa `C2.1` `12/38`).
  - Chính sách kỳ ROE 5 ID đã duyệt (`D2R01/03/05/07/09`): **38/38, 0 sai âm thầm** (`first_pass` `29/38, 0 sw`).
- **Phát hiện quan trọng về tái lập runtime:** Probe `D414/D418` trên 2 máy trùng model digest (`845dbda0…`) và trùng byte request vẫn lệch phản hồi đầu do khác bản Ollama (`0.5.7` CUDA `batch 512` vs `0.40.26` CPU `batch 1024`) → bắt buộc khóa cứng thông số runtime.

---

## Slide 12 · Demo truy vết nguồn (M5), Kiểm thử & Phiên mù 36 câu
**Thông điệp chính:** Đưa hệ thống từ phòng thí nghiệm tới giao diện minh bạch, có thể kiểm chứng ngược về PDF gốc.

- **Ứng dụng Demo M5 (`scripts/demo_m5_app.py`, Streamlit):**
  1. Hiển thị **câu hiểu lại** (mã, kỳ, chỉ số, phạm vi cổ đông).
  2. Hiển thị **kết quả số kèm kỳ và phiên bản báo cáo**.
  3. Hiển thị **công thức áp dụng** & chuỗi bước kế hoạch.
  4. Hiển thị **cảnh báo định vị cụ thể** + khuyến cáo miễn trừ đầu tư.
  5. **Truy vết ngược về ô nguồn & trang/dòng PDF** (nối CSV locator TV1/TV5) + xuất **JSON tái lập** kèm hash Snapshot/config.
- **Độ phủ kiểm thử & Tái lập:** **991 test Python đạt** (gồm 2/2 test `b0-1.2.zip` thật, 81/81 kế hoạch chuẩn) + 22 test giao thức Node + `scripts/run_phase4_reproduce.py`.
- **Trạng thái phiên mù GĐ4 (36 câu giữ riêng — 252 lượt):** 5/5 thành viên đã ký biên bản chốt cổng (`122ed00`), khóa `lock.approved.json` (`160162cf…`) trên bản clone `core.autocrlf=false` (`scorer_sha256` toàn LF `d09cf986…`) và đã kích hoạt chạy ngầm.

---

## Slide 13 · Đối chiếu M1–M5, Giới hạn & Hướng phát triển
**Thông điệp chính:** Hoàn thành nền tảng kỹ thuật M1–M5, công khai trung thực giới hạn và định hướng mở rộng rõ ràng.

| Mục tiêu | Trạng thái | Bằng chứng cốt lõi |
|---|---|---|
| **M1 (Dữ liệu)** | **Đạt** | 26 mã VN30, Snapshot v1/v2/v3 có SHA-256, audit 100 mẫu (96/100) & 52/52 báo cáo |
| **M2 (Chỉ số)** | **Đạt** | 14+2 chỉ số, quy tắc R1–R14 & T1–T8, `semantic_schema_audit_v1`, 991 test đạt |
| **M3 (Benchmark)** | **Đạt** | 30 Pilot, 38 Dev, 42 Test ($\kappa = 0,8843$), 27 Dev-GĐ4 (+A/B/C/D), 36 Holdout |
| **M4 (Thực nghiệm)** | **Đạt GĐ3 & Cổng Dev** | 798 lượt GĐ3 + chẩn đoán 16 ca + vòng `f112091` đạt cổng + khóa phiên mù 252 lượt |
| **M5 (Demo & Tái lập)** | **Đạt xây dựng** | Demo Streamlit truy vết PDF + xuất JSON tái lập + `run_phase4_reproduce.py` |

- **Giới hạn công khai:** (1) 26 mã VN30 & 9 họ câu thiết kế; (2) thiếu `total_liabilities` ngân hàng ở Snapshot khóa & ca `CTG FY2022` `source_unverified`; (3) `faithfulness = N/A`; (4) chưa chạy ablation tách riêng prompt/verifier.
- **Hướng phát triển:** (1) Định tuyến kết hợp `B0` (câu đơn) + `C2.2` (câu ghép) để tối ưu tốc độ; (2) Thực nghiệm ablation & hoán đổi thực thể đo `faithfulness`; (3) Mở rộng dữ liệu ngân hàng & quản lý đa phiên bản báo cáo tự động.
