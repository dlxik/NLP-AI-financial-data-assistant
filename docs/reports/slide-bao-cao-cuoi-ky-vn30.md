# Slide Báo cáo Cuối kỳ — Chuẩn 10 phút trình bày + 5 phút Q&A

> **Bố cục thời gian:** **10 slides** (~1 phút/slide, tổng **10 phút**), bám sát 4 yêu cầu trọng tâm: **(1) Vấn đề BTL giải quyết · (2) Kiến thức NLP vận dụng & Vì sao · (3) Kết quả đạt được · (4) Sẵn sàng 5 phút Q&A**.
> **Cơ sở số liệu:** Nhánh `main` (`122ed00`, mã chạy chốt `f112091`, báo cáo `overleaf_report_nlp_vn30.zip`).

---

## Slide 1 · Trang bìa *(0:00 – 0:30)*
**Trợ lý Hỏi Đáp Dữ liệu Tài chính Tiếng Việt trên BCTC Doanh nghiệp VN30**  
*Kiểm soát sai âm thầm bằng Semantic Parsing nhiều bước, Verifier nghiệp vụ và Truy vết nguồn*

- **Đơn vị:** Viện Trí tuệ Nhân tạo — Trường ĐH Công nghệ — ĐHQGHN · Học phần **Xử lý ngôn ngữ tự nhiên**
- **Nhóm 5 thành viên (tách vai độc lập):**
  - Lê Hồng Phương Chi (`24022270` · TV1: Data & ETL)
  - Nguyễn Thị Thu Cúc (`24022273` · TV2: Semantic Layer, B0 & C)
  - Nguyễn Thị Lan Anh (`24022256` · TV3: LLM Pipeline, Sandbox & Demo M5)
  - Nguyễn Thị Hiền (`24022321` · TV4: Benchmark & Test Keeper)
  - Linh (`24022387` · TV5: Evaluation, QA & Auditor)

---

## Slide 2 · Trọng tâm vấn đề BTL giải quyết *(0:30 – 1:30)*
**Bài toán:** Chuyển câu hỏi tài chính tiếng Việt nhiều bước thành con số chính xác, có truy vết về ô BCTC gốc và **không sai âm thầm**.

**Vì sao LLM thông thường thất bại (4 "bẫy" ngôn ngữ — nghiệp vụ Việt Nam)?**
1. **Đơn vị (`%` vs `pp` vs `times`):** Biên LN 20% → 25% là `+5 pp` (`0,05`), không phải `+25%`; "gấp mấy lần" là `times`.
2. **Kỳ báo cáo (`Q` vs `YTD` vs `FY`):** Doanh thu riêng `Q3` khác lũy kế `9M`; số dư cuối năm (`2024Q4`) khác dòng phát sinh cả năm (`FY2024`).
3. **Mơ hồ ngữ nghĩa ngành & phạm vi:** Ngân hàng không có "Doanh thu thuần" (phải hỏi lại `NII` vs `TOI`); ROE cổ đông mẹ (`roe_ttm`) ≠ ROE toàn tập đoàn (`roe_total`).
4. **Phiên bản báo cáo (`report_version`):** Cùng công thức đúng nhưng chạy trên BCTC quý gốc vs kiểm toán sẽ ra số khác nhau.

> **Câu hỏi nghiên cứu:** So sánh có kiểm soát giữa *luật (B0)*, *LLM sinh mã (A/B)* và *LLM lập kế hoạch có cấu trúc + kiểm tra (C1/C2.1/C2.2)* về **độ đúng hành vi** và **tỷ lệ sai âm thầm**.

---

## Slide 3 · Kiến thức NLP đã vận dụng & Vì sao chọn *(1:30 – 2:45)*
**Trọng tâm kỹ thuật NLP xuyên suốt hệ thống:**

| Kiến thức / Kỹ thuật NLP | Áp dụng ở đâu? | Vì sao chọn cho bài toán này? |
|---|---|---|
| **Rule-based Semantic Parsing & Entity/Slot Extraction** | Hệ nền `B0` (`b0-1.2`) | Tách mã, kỳ, chỉ số, phép toán tất định; làm mốc chuẩn so với LLM. |
| **Program of Thoughts (PoT) / Code Generation** | Nhánh `A` & `B` | Tách bước suy luận ngôn ngữ khỏi tính toán số học (chạy trong Sandbox). |
| **Structured Output / JSON Schema Parsing** | Nhánh `C1`, `C2.1`, `C2.2` | Cấm LLM viết code tự do, ép đầu ra đúng lược đồ để loại bỏ lỗi cú pháp. |
| **Question Decomposition & Sub-query Planning** | Nhánh `C2.2` | Phân rã câu hỏi ghép tiếng Việt thành đồ thị câu hỏi con `Q1..Qk`. |
| **Neuro-symbolic Verification & Self-Repair** | `Verifier 2 tầng` + `Repair` | Kiểm tra ý định tiếng Việt so với kế hoạch JSON trước khi chạy; sửa có ngân sách. |
| **Selective QA & Ambiguity Detection** | `Output Contract` (6 trạng thái) | Biết **hỏi lại** khi mơ hồ (ROE/ngân hàng) và **từ chối** khi thiếu dữ liệu. |
| **NLP Evaluation, Kappa & Paraphrase Robustness** | Bộ chấm 4 đại lượng & Bộ B/C/D | Đo đồng thuận (`κ = 0,8843`), chống overfit từ khóa và kiểm định Bootstrap 2.000 lần. |

---

## Slide 4 · Kiến trúc 5 tầng & Dữ liệu kiểm toán chuẩn hóa *(2:45 – 3:45)*
*(Chèn Hình `fig_architecture.png`)*

- **Kho dữ liệu VN30 (`Snapshot v1.0 / v2.0`):** **26 mã** (15 phi tài chính, 11 ngân hàng), 2020Q1–2026Q3, `9.578` dòng long / `868` dòng wide, khóa cứng SHA-256.
- **Kiểm toán nguồn gốc:**
  - Đối chiếu **100 mẫu phân tầng** với PDF gốc: **`96/100` đạt** (4 ngoại lệ công khai, 100% có `pdf_page`).
  - Xác minh **52/52 báo cáo nguồn** (38 PDF unique có hash) cho tập giữ riêng GĐ4.
- **Lớp ngữ nghĩa (`Semantic Layer v1.0`):** Đóng gói **14 chỉ số chính thức + 2 chỉ số phụ** cùng quy tắc **R1–R14, T1–T8** (ngưỡng mẫu gần 0, bình quân 2 điểm ROE/ROA, chặn thay thế doanh thu ngân hàng) và tự động trả về tọa độ `source_ref` / `source_report_id`.
- **Cô lập đánh giá:** Tách 5 vai trò độc lập (TV1–TV5), gói `b0-1.2.zip` chạy tiến trình riêng (`b0_frozen.py`, SHA-256 `1c20a9fa…`).

---

## Slide 5 · Giao thức đánh giá chống rò rỉ & Bộ chấm 4 đại lượng *(3:45 – 4:40)*
**Vì sao không thể chỉ báo 1 con số Accuracy?** Một hệ thống đoán bừa ra số sai nguy hiểm hơn nhiều so với hệ thống biết dừng lại hoặc hỏi làm rõ.

- **Output Contract (6 trạng thái):** `ok` · `empty_valid` · `missing_data` · `not_meaningful` · `needs_clarification` · `not_applicable` (loại bỏ cảnh báo chung chung).
- **4 đại lượng trên mẫu số toàn phần $N$:**
  - Tỷ lệ trả lời ($A/N$) · Tỷ lệ sai trong lượt đã trả lời ($W/A$) · Đúng toàn bộ ($(A-W)/N$) · **Sai âm thầm ($S_{\text{silent}}/N$)**.
- **Bộ Benchmark đa tầng (chống rò rỉ):**
  - 30 Pilot · 38 Dev-38 · 42 Test GĐ3 (**Cohen's $\kappa = 0,8843$**) · 27 Dev-27 GĐ4 (+ 4 bộ diễn đạt A/B/C/D) · 36 Holdout GĐ4 (TV4–TV5 khớp 36/36 nhãn, 30/30 số).
- **Kiểm định chặt chẽ:** Đã qua bài *"tấn công bộ chấm"* (4 kịch bản giả lập gian lận) + **Bootstrap 2.000 lần theo cụm họ câu**.

---

## Slide 6 · Kết quả GĐ3 (798 lượt, 42 câu ghép): Phát hiện cốt lõi *(4:40 – 5:45)*
*(Chèn Hình trái của `fig_gd3_gd4_results.png`)*

| Hệ thống (`qwen2.5:3b`, 3 seed) | Tỷ lệ trả lời ($A/N$) | Đúng toàn bộ | **Sai âm thầm / $N$** |
|---|---:|---:|---:|
| `B0` (quy tắc) | 14,3% | 0% | 14,3% |
| `A` (LLM + Pandas) · lần đầu | 23,8% | 0% | 23,8% |
| **`A` (LLM + Pandas) · tự sửa** | **95,2%** | **0%** | **95,2%** |
| `B` (LLM + hàm chuẩn) · tự sửa | 2,4% | 0% | 2,4% |
| `C1` (JSON giới hạn) · tự sửa | 14,3% | 0% | 14,3% |

**Chẩn đoán 3 nguyên nhân gốc (từ 16 ca lỗi mẫu độc lập):**
1. **Tự sửa mã làm bùng nổ sai âm thầm ở A (`23,8% → 95,2%`):** vá được lỗi cú pháp Python nhưng sai kỳ/đơn vị/công thức tài chính (dù Sandbox đạt 12/12 ca bảo mật).
2. **`C1` không biểu đạt được 20/27 cấu trúc câu ghép** (thiếu bước trung gian → báo `unsupported` 108/126 lượt).
3. **Lệch phiên bản nguồn (`6/14` khớp Snapshot v1.0 vs `14/14` trên ô niêm phong)** & **mất mã–kỳ khi hỏi lại ROE**.

---

## Slide 7 · Giải pháp GĐ4: Kiến trúc C2.2 (Sub-query Plan + Verifier 2 tầng) *(5:45 – 6:45)*
**Ý tưởng NLP cốt lõi:** Chuyển từ *sinh mã tự do* sang **phân rã kế hoạch nhiều bước có kiểm chứng ngữ nghĩa trước khi tính**.

1. **Bước 1 — Decomposition & Sub-query Plan (`qwen2.5:7b`):** LLM phân rã câu tiếng Việt thành ý định (`intent`, `tickers`, `periods`, `ownership_scope`, `expected_unit`) và đồ thị bước `Q1..Qk` (`lookup`, `add/subtract/multiply/divide`, `avg`, `pct_change`, `diff_pp`).
2. **Bước 2 — Parser đồ thị & kỳ:** Kiểm tra DAG, toán hạng tham chiếu bước trước, định dạng kỳ rõ ràng (`FY`/`Q`/`YTD`).
3. **Bước 3 — Verifier 2 tầng (Neuro-symbolic Guard):**
   - **Chặn cứng:** nhầm số dư `BS.NCI` với LNST cổ đông thiểu số, dùng bình quân khi đề đòi số cuối năm, đảo chiều chia ROE, xung đột phạm vi ROE chưa hỏi lại, sai đơn vị `VND/pp/times`.
   - **Tín hiệu mềm:** nhắc sửa 1 lần trong `repair` (tối đa 3 lượt gọi, giữ JSON cũ ở lượt sửa đầu).
4. **Bước 4 — Executor tất định:** Tính trên `FactStore` + gắn trace & ô nguồn → **81/81 kế hoạch chuẩn đạt 100%**.

---

## Slide 8 · Kết quả đột phá GĐ4 tại `f112091`: Dev-27 & Khái quát hóa Bộ D *(6:45 – 7:55)*
*(Chèn Hình phải của `fig_gd3_gd4_results.png` và `fig_dev38_and_paraphrase.png`)*

| Tập (`qwen2.5:7b`, chấm độc lập TV5) | Hệ thống | Đúng hành vi | Đúng số | **Sai âm thầm** |
|---|---|---:|---:|---:|
| Dev-27 gốc | `B0` / `C2.1` | 2/27 / 11/27 | 2/23 / 7/23 | 9/27 / 13/27 |
| **Dev-27 gốc (`f112091`, 2 lượt)** | **`C2.2 repair`** | **21/27** | **17/23** | **0/27** |
| Bộ B (`39f264d`) → Bộ C (`f7a601c`) | `C2.2 repair` | 13/27 → 16/27 | 10/23 → 14/23 | 7/27 → 2/27 |
| **Bộ D mới chưa lộ (`f112091`)** | **`C2.2 repair`** | **19/27** | **15/23** | **2/27** |
| **Dev-38 `pdf-candidate` (`f112091`)** | **`C2.2 repair`** | **33/38** (*38/38* ROE) | **33/38** (*38/38*) | **5/38** (*0/38*) |

- **Vượt trội có ý nghĩa thống kê:** `C2.2` hơn `C2.1` **+10 câu đúng số** (Bootstrap CI 95%: `+18` đến `+68` điểm %) và giảm **13 sai âm thầm** (`−70` đến `−26` điểm %); 2 lượt Dev-27 gốc **trùng byte 100%** (dao động = 0).
- **Khái quát hóa đạt ngưỡng cổng Dev:** Trên **Bộ D hoàn toàn mới chưa từng lộ** (độ giống tối đa `0,680`), `C2.2` giữ **19/27** (giảm đúng 2 câu, đạt trần `≤ 2`), vượt xa `B0` đóng băng (`3/27`, 7 sw).
- **Phát hiện tái lập runtime:** Probe `D414/D418` cho thấy khác phiên bản Ollama (`0.5.7` CUDA vs `0.40.26` CPU) làm lệch phản hồi đầu dù cùng model digest → bắt buộc khóa cứng môi trường.

---

## Slide 9 · Demo truy vết nguồn (M5), Kiểm thử & Phiên mù 36 câu *(7:55 – 8:55)*
- **Demo tương tác M5 (`scripts/demo_m5_app.py` — Streamlit):**
  - Nhập câu hỏi tiếng Việt → hiển thị đủ **5 yếu tố**: *(1)* Câu hiểu lại (mã, kỳ, chỉ số, phạm vi), *(2)* Con số kèm kỳ & phiên bản báo cáo, *(3)* Công thức & đồ thị bước, *(4)* Cảnh báo định vị cụ thể + disclaimer đầu tư, *(5)* **Truy vết ngược tới mã báo cáo & trang/dòng PDF gốc** + xuất JSON tái lập.
- **Độ tin cậy kỹ thuật:** **991/991 test Python đạt** (gồm 2/2 test gói `b0-1.2.zip` thật, 81/81 kế hoạch chuẩn) + 22 test Node + `scripts/run_phase4_reproduce.py`.
- **Phiên mù 36 câu GĐ4 (252 lượt):** Đã đạt cổng Dev, ký duyệt 5/5 thành viên (`122ed00`) và lập hồ sơ khóa `lock.approved.json` (`160162cf…`, `scorer_sha256` toàn LF `d09cf986…`) trên bản clone `core.autocrlf=false`.

---

## Slide 10 · Tổng kết M1–M5, Giới hạn & Hướng phát triển *(8:55 – 10:00)*
- **Hoàn thành đủ 5 mục tiêu M1–M5:** Dữ liệu VN30 kiểm toán PDF (`M1`) · Lớp ngữ nghĩa 14+2 chỉ số (`M2`) · Benchmark chống rò rỉ $\kappa = 0,8843$ (`M3`) · Thực nghiệm GĐ3 + bước nhảy C2.2 GĐ4 (`M4`) · Demo truy vết PDF & 991 test tái lập (`M5`).
- **Giá trị cốt lõi rút ra:** Trong bài toán NLP định lượng có rủi ro cao (tài chính), **tách lập luận có cấu trúc + kiểm chứng nghiệp vụ trước thực thi (`C2.2`)** an toàn và hiệu quả hơn hẳn để LLM tự viết code (`A`), triệt tiêu sai âm thầm từ `95,2%` (GĐ3) xuống `0%` trên Dev-27 và `2/27` trên Bộ D chưa lộ.
- **Giới hạn công khai:** 26 mã VN30 & 9 họ câu; thiếu `total_liabilities` ngân hàng ở Snapshot khóa & ca `CTG FY2022` `source_unverified`; `faithfulness = N/A`; chưa tách ablation riêng prompt vs verifier.
- **Hướng phát triển:** Định tuyến lai `B0` (câu đơn) + `C2.2` (câu ghép); thực nghiệm ablation & hoán đổi thực thể đo `faithfulness`; mở rộng dữ liệu ngân hàng & đa phiên bản tự động.

---

## Phụ lục chuẩn bị cho 5 phút Q&A (Câu hỏi giảng viên hay hỏi & cách trả lời 20 giây)

1. **Vì sao GĐ3 cả 4 phương pháp đều 0% mà GĐ4 lại lên được 21/27 (Dev-27) và 19/27 (Bộ D)?**
   > GĐ3 dùng mô hình nhỏ `qwen2.5:3b`, ngôn ngữ `C1` thiếu bước trung gian (không viết được 20/27 câu ghép), và Snapshot v1.0 có lệch phiên bản nguồn ở 7/14 ca chẩn đoán. GĐ4 nâng lên `7B`, dùng Snapshot v2.0 và đổi kiến trúc sang phân rã kế hoạch nhiều bước + Verifier 2 tầng (`C2.2`) nên vượt từ `11/27` (`C2.1`) lên `21/27` (`0` sai âm thầm) và giữ `19/27` trên Bộ D chưa lộ.
2. **Verifier dùng luật có bị overfit vào câu Dev không?**
   > Nhóm đã phát hiện chính hiện tượng này khi Bộ B ở `v0.8` r1 tụt từ `20/27` xuống `9/27`. Vì vậy nhóm đổi thiết kế sang kiểm tra cấu trúc nghiệp vụ (đồ thị, phạm vi sở hữu, cơ sở mẫu số, đơn vị) và dùng **Bộ D hoàn toàn mới chưa từng mở cho người sửa** để kiểm chứng độc lập — kết quả giữ `19/27` (giảm đúng 2 câu), chứng minh đã khái quát hóa tốt hơn nhiều.
3. **Tại sao không dùng RAG văn bản thuần hoặc Text-to-SQL?**
   > RAG văn bản thuần dễ sai số học và không đảm bảo công thức kế toán; nhánh Text-to-SQL (`D` trên DuckDB) đã kiểm tích hợp nhưng vẫn dễ sai định nghĩa nghiệp vụ & nhãn Output Contract khi dùng mô hình 7B chưa tinh chỉnh; còn `B1` (CSV thô) vượt ngưỡng 401.149 token so với context 8.192. `C2.2` kết hợp Lớp ngữ nghĩa tất định giúp kiểm soát tuyệt đối công thức và truy vết về tận ô PDF.
4. **Điểm khác biệt nhất về mặt đánh giá NLP của nhóm là gì?**
   > Tách **sai âm thầm** khỏi lỗi thực thi, áp dụng **tách 5 vai trò độc lập** (không rò rỉ Test), kiểm **Cohen's $\kappa = 0,8843$**, vượt qua bài **tấn công bộ chấm** và dùng **Bootstrap 2.000 lần theo cụm họ câu** (không gộp 3 seed chạy McNemar).
5. **Nếu dùng trong thực tế tài chính, hệ thống đã đủ an toàn chưa?**
   > Chưa thể dùng trực tiếp để ra quyết định đầu tư (hệ thống luôn hiển thị disclaimer và vẫn còn `2/27` sai âm thầm trên Bộ D, `6/27` lỗi thực thi). Tuy nhiên cơ chế truy vết về đúng trang/dòng PDF gốc giúp chuyên viên phân tích kiểm chứng lại con số trong vài giây thay vì tin mù quáng vào AI.
