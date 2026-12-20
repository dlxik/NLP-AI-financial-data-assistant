# Bộ Slide Báo Cáo Tiến Độ (16 Trang) — Trợ Lý Hỏi Đáp Dữ Liệu Tài Chính Tiếng Việt

> **Cách dùng:** Phần đầu mỗi slide giữ chữ thật gọn để chiếu trên màn hình; ngay bên dưới từng slide có quyết định kỹ thuật là mục **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật** (nêu rõ: *bài báo trước giải quyết gì* → *điểm khác biệt của nhóm* → *tại sao nhóm chọn làm như vậy*), tiếp theo là **Gợi ý bố cục** và **Gợi ý lời nói** để trình bày & phản biện. Toàn bộ ví dụ đều dùng số liệu giả lập công khai, không lộ dữ liệu Test.

---

## Mục lục bộ slide (16 Trang · 5 Phần)

- **[Mở đầu & Tổng quan](#phan-0)**
  - [Slide 01 · Trang bìa: Trợ lý AI Hỏi Đáp Dữ Liệu Tài Chính Tiếng Việt (VN30)](#slide-01)
  - [Slide 02 · Mục lục & Cấu trúc bài báo cáo (5 Phần)](#slide-02)
- **[Phần I · Đặt vấn đề, Bẫy tài chính VN & Định vị nghiên cứu](#phan-1)**
  - [Slide 03 · Mở đầu: *"Từ 10% lên 12% là tăng bao nhiêu?"*](#slide-03) — *Xử lý mơ hồ `policy="clarify"` (Poelitz et al., 2025)*
  - [Slide 04 · Bốn "bẫy tài chính" khiến AI dễ trả lời sai âm thầm](#slide-04) — *Chuẩn hóa BCTC VN30, `YTD→Q` & đặc thù ngành (FinanceBench, 2023; ViNumQA, 2025)*
  - [Slide 05 · Đặt cạnh sản phẩm thị trường, Nghiên cứu học thuật & Giá trị riêng](#slide-05) — *Kiến trúc kiểm soát rủi ro vs Fine-tune (FinQA, FinanceBench, ViNumQA)*
- **[Phần II · Kiến trúc hệ thống, Thiết kế đối chứng 4 nhánh & Quy tắc dừng](#phan-2)**
  - [Slide 06 · Kiến trúc tổng thể 5 tầng của hệ thống](#slide-06) — *`Semantic Layer` trung tâm & Output Contract 6 trạng thái (Rumiantsau & Fokeev, 2026)*
  - [Slide 07 · Thiết kế đối chứng 4 phương pháp & 3 cặp so sánh](#slide-07) — *`B0, A, B, C` (PoT, 2023; BINDER, 2023; SMQ, 2026; FinQA, 2021)*
  - [Slide 08 · Ví dụ minh họa 1: Cùng 1 câu hỏi qua 4 phương pháp (`SYN_B`)](#slide-08) — *Bộ toán tử biến đổi đóng `[ytd|ttm][_][yoy|qoq][_pp]`*
  - [Slide 09 · Ví dụ minh họa 2: Khi nào hệ thống PHẢI dừng lại?](#slide-09) — *Từ chối trả lời & ràng buộc toàn vẹn dữ liệu (Wen et al., 2025; Chen et al., 2025)*
- **[Phần III · Hạ tầng đã hoàn thiện, Thiết lập Test mù & Kết quả chính thức](#phan-3)**
  - [Slide 10 · Thành quả đã hoàn thiện qua 3 giai đoạn (GĐ1 → GĐ3)](#slide-10) — *`Snapshot v1.0` toàn cục, Không Fine-tune `qwen2.5:3b` & Sandbox `12/12`*
  - [Slide 11 · Cơ chế Test mù độc lập & Bộ 4 đại lượng đánh giá](#slide-11) — *Khung `Coverage – Selective Risk – Silent Error` thay vì chỉ đo `EA`*
  - [Slide 12 · Kết quả chính thức trên 42 câu Test ghép (`Scorer v1.2`)](#slide-12) — *Phân hóa hành vi rủi ro khi `EA = 0%`*
- **[Phần IV · Phân tích chuyên sâu & Chẩn đoán cơ chế lỗi gốc](#phan-4)**
  - [Slide 13 · Phát hiện 1: *"Sửa lỗi chạy"* lại phóng đại Sai âm thầm](#slide-13) — *Đối chứng `Self-Repair` trên sinh mã tự do (`A`) vs truy vấn đóng (`C`)*
  - [Slide 14 · Phát hiện 2: Chẩn đoán độc lập 16 lượt lỗi mẫu (Mục 6.5)](#slide-14) — *Lệch `report_version` vs Trần biểu đạt `c-query-1.0` vs Ngữ cảnh clarify*
- **[Phần V · Tiến độ tổng thể, Demo truy vết & Định hướng Giai đoạn 4](#phan-5)**
  - [Slide 15 · Tiến độ 5 Mục tiêu (`M1–M5`), Giới hạn & Demo truy vết GĐ4](#slide-15) — *Thiết kế truy vết 5 lớp `source_ref` về ô PDF gốc (BINDER, 2023)*
  - [Slide 16 · Phân công Giai đoạn 4 & Xin ý kiến Giảng viên](#slide-16) — *Lộ trình ưu tiên giữa mở rộng phép ghép `c-query` và đồng nhất `report_version`*

---

<a id="phan-0"></a>
## Mở đầu & Tổng quan

<a id="slide-01"></a>
### Slide 01 · Trợ lý AI Hỏi Đáp Dữ Liệu Tài Chính Tiếng Việt (VN30)

*Báo cáo Tiến độ Giai đoạn 1–3 • Ngày 15/12/2026*

- **Đề tài:** Đánh giá độ tin cậy của AI khi tính toán các câu hỏi tài chính tiếng Việt nhiều bước (`fin-assistant`)
- **Nhóm thực hiện:** 5 thành viên (Chi, Cúc, Lanh, Hiền, Linh)
- **Con số nổi bật:** **`26` mã VN30 · `4` kiến trúc đối chứng · `798` lượt chạy mù**

- **Gợi ý bố cục:** Trang bìa nền sáng, 3 thẻ số KPI lớn đặt ở chân trang (`26 mã VN30`, `4 nhánh xử lý`, `798 lượt thử nghiệm`).
- **Gợi ý lời nói:** *"Hôm nay nhóm em báo cáo tiến độ đến hết Giai đoạn 3: mục tiêu không chỉ là AI trả lời trôi chảy, mà là trả lời đúng phép tính tài chính Việt Nam và không sai âm thầm."*

---

<a id="slide-02"></a>
### Slide 02 · Mục lục & Cấu trúc bài báo cáo

*Hành trình từ bài toán sai âm thầm trên BCTC Việt Nam đến thực nghiệm đối chứng 4 kiến trúc*

| Phần | Nội dung trọng tâm | Trang |
|---|---|---:|
| **Phần I** | **Đặt vấn đề & Định vị nghiên cứu:** Câu hỏi đa nghĩa, 4 bẫy BCTC VN & khoảng trống học thuật | `Slide 03–05` |
| **Phần II** | **Kiến trúc & Đối chứng:** Hệ thống 5 tầng (`Semantic Layer`), 4 nhánh (`B0, A, B, C`) & quy tắc dừng | `Slide 06–09` |
| **Phần III** | **Thực nghiệm & Kết quả:** Hạ tầng GĐ1–GĐ3, cơ chế Test mù 4 đại lượng & bảng điểm `798` lượt | `Slide 10–12` |
| **Phần IV** | **Chẩn đoán cơ chế lỗi:** Nghịch lý *"tự sửa code tăng sai âm thầm"* & rà soát độc lập `16` ca lỗi | `Slide 13–14` |
| **Phần V** | **Tổng kết & Giai đoạn 4:** Tiến độ `M1–M5`, thiết kế Demo truy vết 5 lớp & xin ý kiến Giảng viên | `Slide 15–16` |

- **Gợi ý bố cục:** Lộ trình 5 thẻ ngang đánh số `I → V`, tô đậm màu nhấn ở **Phần II** (thiết kế kiến trúc đối chứng) và **Phần III–IV** (kết quả & phát hiện thực nghiệm Giai đoạn 3).
- **Gợi ý lời nói:** *"Bài báo cáo hôm nay đi qua 5 phần: từ các bẫy số liệu đặc thù của BCTC Việt Nam và đối chiếu nghiên cứu liên quan, nhóm trình bày kiến trúc đối chứng 4 phương pháp, kết quả 798 lượt chạy Test mù, chẩn đoán nguyên nhân gốc và kế hoạch hoàn thiện Demo ở Giai đoạn 4."*

---

<a id="phan-1"></a>
## Phần I · Đặt vấn đề, Bẫy tài chính VN & Định vị nghiên cứu

<a id="slide-03"></a>
### Slide 03 · Mở đầu: *"Từ 10% lên 12% là tăng bao nhiêu?"*

*Cùng một câu hỏi tiếng Việt — Hai đáp số đúng toán học nhưng khác bản chất*

| Cách hiểu | Phép tính | Đáp số | Ý nghĩa tài chính |
|---|---|---|---|
| **Hiểu 1: Mức chênh tuyệt đối** | `12% − 10%` | **`+2 điểm phần trăm`** | Tăng thêm 2 điểm `%` (`pp`) |
| **Hiểu 2: Tốc độ tăng tương đối** | `(12% − 10%) / 10%` | **`+20%`** | Tăng tương đối 20% so với nền cũ |

- **Thông điệp & Quyết định kỹ thuật:** Khi câu hỏi thiếu tham số hoặc đa nghĩa đơn vị, hệ thống phải **hiển thị rõ giả định mặc định** hoặc kích hoạt **`policy="clarify"` (`NEEDS_CLARIFICATION`)**, tuyệt đối không tự chọn ngầm 1 số.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Cơ chế xử lý mơ hồ — RQ3):**
  - **Bài báo trước giải quyết gì:** *Poelitz et al. (2025 — `arXiv:2503.14167`, Synthetic Clarification and Correction Dialogues about Data-Centric Tasks)* giải quyết bài toán phát hiện tham số thiếu hoặc mơ hồ trên dữ liệu bảng để đặt câu hỏi làm rõ và cập nhật phản hồi người dùng, đánh giá qua *Clarification Trigger Accuracy* và *Recovery Rate*.
  - **Điểm khác biệt của nhóm:** Poelitz et al. sinh dữ liệu hội thoại tổng hợp đa lượt để đánh giá khả năng tự hội thoại của LLM; ngược lại, `fin-assistant` thiết kế `policy="clarify"` (RQ3) khóa chặt trên bộ quy tắc `B0` / `Semantic Layer` ở lượt hỏi đơn, bắt buộc đính kèm các lựa chọn tường minh + mã doanh nghiệp/kỳ, đồng thời kiểm định bằng bộ ca **"tấn công bộ chấm"** (phạt nặng mô hình hỏi lại tràn lan ở câu đã rõ nghĩa).
  - **Tại sao nhóm làm như thế:** (1) Trong tài chính, đoán ngầm giữa `+2 điểm %` và `+20%` gây lệch gấp 10 lần mà người đọc không nhận ra; (2) Vì không khảo sát người dùng thật đa lượt trong benchmark đóng băng, việc đánh giá ở lượt đơn trên tập nhãn mơ hồ độc lập giúp đo khách quan khả năng phát hiện mơ hồ mà không phải tự suy đoán "ý định thật" của người hỏi, đồng thời chặn mô hình lách điểm bằng mẹo "câu nào cũng hỏi lại".

- **Gợi ý bố cục:** Chia đôi màn hình thành 2 khối đối xứng (`+2 điểm %` bên trái, `+20%` bên phải) cùng một hộp câu hỏi chung ở trên; ghi chú nhỏ ở dưới: *Số liệu minh họa*.
- **Gợi ý lời nói:** *"Nếu người dùng hỏi ngắn gọn như vậy, cả +2 điểm % lẫn +20% đều đúng toán học. Khác với các nghiên cứu hội thoại tổng hợp đa lượt như Poelitz et al. (2025), nhóm khóa chính sách hỏi làm rõ ngay trong lớp ngữ nghĩa kèm kiểm thử chống hỏi thừa để AI không chọn bừa một con số."*

---

<a id="slide-04"></a>
### Slide 04 · Bốn "bẫy tài chính" khiến AI dễ trả lời sai âm thầm

*Sai âm thầm = Con số nghe hợp lý, nhưng sai kỳ, sai đơn vị hoặc sai phạm vi mà không cảnh báo*

1. **Đơn vị `%` vs điểm phần trăm (`SYN_B`):** Biên lợi nhuận `20% → 25%` là `+5 điểm %` chứ không phải `+25%`.
2. **Quý đơn lẻ vs Lũy kế (`SYN_A`):** Q1=`100`, Q2=`120`, Q3=`180` tỷ → riêng Q3 là **`180` tỷ**, lũy kế 9 tháng là **`400` tỷ** (cần quy đổi `YTD→Q`).
3. **Đặc thù kế toán VN (`SYN_BANK`, `SYN_E`):** Ngân hàng (`VCB`, `TCB`...) không có *Doanh thu thuần*; ROE phải tách *cổ đông mẹ* vs *toàn tập đoàn* và dừng khi thiếu vốn đầu kỳ.
4. **Phiên bản báo cáo (`report_version`):** Số quý công bố ban đầu vs số kiểm toán trình bày lại (`is_restated`) ở năm sau cho kết quả khác nhau dù cùng công thức.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Chuẩn hóa miền BCTC Việt Nam & Đặc thù ngành):**
  - **Bài báo trước giải quyết gì:**
    - *FinanceBench (Islam et al., 2023 — `arXiv:2311.11944`)* chỉ ra tỷ lệ ảo giác tự tin rất cao của LLM trên BCTC thực tế và phân loại các chỉ số không áp dụng cho đặc thù ngành (như nhóm ngân hàng).
    - *ViNumQA (VLSP 2025 Challenge & Chu et al., VLSP 2025)* xây dựng benchmark hỏi đáp suy luận số học trên BCTC doanh nghiệp Việt Nam (2020–2025), giải quyết đặc thù định dạng số và kỳ báo cáo tiếng Việt bằng cách tối ưu hóa/tinh chỉnh mô hình sinh chương trình đọc bảng.
  - **Điểm khác biệt của nhóm:**
    - So với *FinanceBench* (đánh giá các hệ thống RAG/LLM đọc tài liệu PDF dài trên BCTC Mỹ), `fin-assistant` chuẩn hóa BCTC VN30 vào kho `FactStore` có theo dõi `report_version` / `as_of_date` và **mã hóa cứng quy tắc nghiệp vụ ngành thành trạng thái đầu ra tường minh** (`NEEDS_CLARIFICATION`, `NOT_MEANINGFUL`).
    - So với *ViNumQA* (tập trung huấn luyện/fine-tune mô hình đọc bảng trực tiếp), `fin-assistant` **không fine-tune LLM** mà chuyển việc xử lý `YTD→Q` (tách biến `flow` vs `stock`) và chuẩn hóa đơn vị về tầng ETL + `Semantic Layer`.
  - **Tại sao nhóm làm như thế:** BCTC Việt Nam thường công bố số lũy kế (`6T`, `9T`) đan xen số quý và khác biệt hoàn toàn biểu mẫu giữa ngân hàng với doanh nghiệp phi tài chính. Nếu để LLM tự đọc bảng thô hoặc chỉ dựa vào trọng số fine-tune trên tập dữ liệu nhỏ, mô hình rất dễ lấy nhầm số lũy kế để tính tăng trưởng quý hoặc bịa chỉ tiêu cho ngân hàng mà không thể kiểm toán được bước sai.

- **Gợi ý bố cục:** Lưới `2×2` gồm 4 thẻ vuông có biểu tượng + con số đậm ở mỗi thẻ (`20% → 25%`, `180 vs 400 tỷ`, `NII / TOI`, `Quý gốc vs Kiểm toán`).
- **Gợi ý lời nói:** *"Đây là 4 lỗi thực tế hay gặp nhất trên BCTC Việt Nam. Kế thừa phát hiện về ảo giác đặc thù ngành của FinanceBench và bối cảnh tiếng Việt của ViNumQA, nhóm chọn khóa cứng quy tắc quy đổi lũy kế YTD→Q và phân tách ngân hàng ngay từ tầng dữ liệu và ngữ nghĩa thay vì để LLM tự đoán trên bảng thô."*

---

<a id="slide-05"></a>
### Slide 05 · Đặt cạnh sản phẩm thị trường, Nghiên cứu học thuật & Giá trị riêng

*Không chỉ trích dẫn tài liệu hay fine-tune đọc bảng lẻ — Nhóm kiểm chứng toàn chuỗi qua 4 kiến trúc*

| Nhóm tham chiếu | Hệ thống / Công trình tiêu biểu | Cách tiếp cận sẵn có | Điểm khác biệt của `fin-assistant` |
|---|---|---|---|
| **Sản phẩm thị trường** | **FiinTrade** · **AlphaSense** | Tra bảng chỉ số dựng sẵn hoặc RAG tóm tắt dẫn về trang PDF | Kiểm chứng khâu **chuyển câu hỏi tiếng Việt sang phép tính**, ô nguồn & kỳ |
| **Financial QA quốc tế** | **FinQA** *(2021)* · **FinanceBench** *(2023)* | Đọc bảng + văn bản BCTC Mỹ (S&P 500 / PDF dài) bằng DSL số học hoặc RAG | Chuyên biệt hóa cho **BCTC VN30 tiếng Việt** (`YTD→Q`, tách cổ đông mẹ, ngân hàng) |
| **Financial QA tiếng Việt** | **ViNumQA** *(VLSP 2025 / Chu et al.)* | Huấn luyện / tinh chỉnh (fine-tune) LLM đọc bảng trực tiếp để tối ưu *EA/PA* | **Không fine-tune LLM**; đối chứng **4 kiến trúc (`B0, A, B, C`)** & đo riêng **Sai âm thầm** |

*(Đối chiếu sản phẩm thị trường dựa theo tài liệu chức năng công khai; nhóm chưa chạy bộ Test lên FiinTrade hoặc AlphaSense.)*

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Định vị hướng tiếp cận Kiến trúc thay vì Fine-tune):**
  - **Bài báo trước giải quyết gì:** *FinQA (Chen et al., EMNLP 2021)* và *ViNumQA (Chu et al., VLSP 2025)* giải bài toán suy luận số học trên bảng BCTC đính kèm sẵn cho từng câu hỏi bằng cách huấn luyện mô hình sinh chương trình tính toán; *FinanceBench (Islam et al., 2023)* đánh giá khả năng truy xuất và trả lời trên tài liệu BCTC dài.
  - **Điểm khác biệt của nhóm:** Thay vì giả định mỗi câu hỏi đã được cắt sẵn đúng 1 bảng con liên quan rồi fine-tune mô hình tối đa hóa *Execution Accuracy (EA)*, nhóm đặt mô hình không fine-tune lên một kho dữ liệu đa doanh nghiệp, đa kỳ (`FactStore` VN30) và thay đổi có kiểm soát kiến trúc trung gian (`B0, A, B, C`) để đo sự đánh đổi giữa độ bao phủ và rủi ro sai âm thầm.
  - **Tại sao nhóm làm như thế:** Trong thực tế triển khai trợ lý tài chính với nguồn lực hạn chế và yêu cầu kiểm toán khắt khe, doanh nghiệp cần biết **kiến trúc nào chặn được câu trả lời sai tự tin** trên kho dữ liệu sống nhiều kỳ, chứ không chỉ mô hình nào học thuộc tốt hơn trên các bảng cắt sẵn.

- **Gợi ý bố cục:** Bảng 3 dòng thoáng chữ phân rõ 3 tầng (Thị trường / Quốc tế / Việt Nam); tô nhấn cột bên phải ("Điểm khác biệt của `fin-assistant`").
- **Gợi ý lời nói:** *"Đặt cạnh cả công cụ thị trường lẫn các nghiên cứu như FinQA, FinanceBench và ViNumQA tại VLSP 2025, giá trị riêng của đề tài là không fine-tune mô hình đọc bảng lẻ mà kiểm soát rủi ro sai âm thầm thông qua kiến trúc Semantic Layer và phép đối chứng 4 phương pháp."*

---

<a id="phan-2"></a>
## Phần II · Kiến trúc hệ thống, Thiết kế đối chứng 4 nhánh & Quy tắc dừng

<a id="slide-06"></a>
### Slide 06 · Kiến trúc tổng thể 5 tầng của hệ thống

*Cùng đầu vào dữ liệu — Khác nhau ở mức độ "tự do" của mô hình ngôn ngữ*

```mermaid
flowchart TD
    Q["Câu hỏi tiếng Việt + Ngày hỏi"] --> B0["B0: Bộ quy tắc viết sẵn"]
    Q --> A["A: LLM viết mã Pandas"]
    Q --> B["B: LLM viết mã gọi hàm chuẩn"]
    Q --> C["C: LLM điền truy vấn JSON (c-query-1.0)"]

    A --> SB["Môi trường chạy cô lập Sandbox"]
    B --> SB
    SB --> DW["Snapshot v1.0: Bảng rộng 858 dòng"]

    B0 --> SL["Semantic Layer: 16 chỉ số chuẩn + Quy tắc ngành/kỳ"]
    C --> SL
    SB --> SL
    SL --> DL["FactStore (Snapshot v1.0): Bảng dài 9.582 dòng"]

    B0 --> OC["Đầu ra thống nhất: 6 trạng thái + Công thức + source_ref"]
    SB --> OC
    C --> OC
```

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Kiến trúc `Semantic Layer` trung tâm & Hợp đồng đầu ra 6 trạng thái):**
  - **1. Tầng `Semantic Layer` chuẩn hóa trên `FactStore`:**
    - *Bài báo trước giải quyết gì:* *Rumiantsau & Fokeev (2026 — `arXiv:2604.25149`, Semantic Layers for Reliable LLM-Powered Data Analytics)* đo lường đối chứng độ chính xác, tỷ lệ từ chối và tỷ lệ ảo giác khi đặt một lớp Semantic Layer chuẩn hóa định nghĩa chỉ số, vai trò thời gian và quy tắc tổng hợp thay vì để LLM truy vấn trực tiếp lên schema dữ liệu thô.
    - *Điểm khác biệt của nhóm:* Nghiên cứu của Rumiantsau & Fokeev thực hiện trên dữ liệu phân tích doanh nghiệp tổng quát bằng tiếng Anh; `fin-assistant` thiết kế `Semantic Layer` chuyên biệt cho kế toán BCTC VN30 tiếng Việt, tích hợp sẵn quy đổi lũy kế `YTD→Q`, kiểm tra điều kiện biên kế toán (vốn chủ âm, thiếu đầu kỳ, mẫu số `0`) và gắn mã truy vết `source_ref` về tận ô PDF gốc.
    - *Tại sao nhóm làm như thế:* Đóng gói một lần toàn bộ công thức và ràng buộc kế toán Việt Nam vào `Semantic Layer` (kiểm thử bằng unit test tất định) giúp triệt tiêu rủi ro LLM tự nhớ sai hoặc tự chế công thức tài chính ở từng lượt hỏi.
  - **2. Hợp đồng đầu ra thống nhất 6 trạng thái (`ok`, `empty_valid`, `MISSING_DATA`, `NOT_MEANINGFUL`, `NEEDS_CLARIFICATION`, `out_of_scope`):**
    - *Bài báo trước giải quyết gì:* *FinanceBench (Islam et al., 2023)* và *Know Your Limits (Wen et al., TACL 2025)* phân tách câu trả lời đúng, ảo giác và từ chối trả lời (Refusal/Abstention).
    - *Điểm khác biệt & Lý do của nhóm:* Thay vì cho mô hình trả lời/từ chối bằng văn bản tự do (khó chấm tự động và dễ lách bằng câu rào đón mơ hồ), nhóm ép cả 4 kiến trúc xuất chung một JSON Output Contract 6 trạng thái kèm mã/kỳ/ô nguồn để bộ chấm tự động đối sánh hoàn toàn công bằng.

- **Gợi ý bố cục:** Đặt sơ đồ làm trung tâm toàn slide; thêm nhãn ghi chú 6 trạng thái ở góc dưới (`ok`, `rỗng hợp lệ`, `MISSING_DATA`, `NOT_MEANINGFUL`, `NEEDS_CLARIFICATION`, `ngoài phạm vi`).
- **Gợi ý lời nói:** *"Tương đồng với hướng dùng Semantic Layer giảm ảo giác của Rumiantsau & Fokeev (2026), nhóm đặt lớp ngữ nghĩa 16 chỉ số chuẩn ở trung tâm, nhưng mở rộng thêm quy tắc kế toán VN30 và ép mọi nhánh xuất chung hợp đồng 6 trạng thái để chấm tự động công bằng."*

---

<a id="slide-07"></a>
### Slide 07 · Thiết kế đối chứng 4 phương pháp & 3 cặp so sánh

*Thay đổi từng biến số kiến trúc để biết lỗi phát sinh ở khâu nào*

| Nhánh | Cơ chế xử lý & Nền tảng nghiên cứu gần nhất | Cặp so sánh | Điều đo được |
|---|---|---|---|
| **B0** | Quy tắc cố định tiếng Việt → Bộ thực thi chuẩn | **B0 vs C** | Khác biệt thuần túy ở **khâu hiểu câu** (quy tắc vs LLM) |
| **A** | LLM sinh mã Pandas trong Sandbox *(đối chiếu **PoT**, 2023)* | **A vs B** | Tác dụng chống sai công thức của **`Semantic Layer`** |
| **B** | LLM sinh mã gọi hàm `get_metric`, `rank`, `screen` *(đối chiếu **BINDER**, 2023)* | **B vs C** | Đánh đổi giữa **viết mã tự do vs truy vấn JSON đóng** |
| **C** | LLM điền JSON `c-query-1.0` → Bộ thực thi *(đối chiếu **SMQ**, 2026 & **FinQA**, 2021)* | — | Dùng chung 100% Bộ thực thi Python với **B0** |

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật cho từng nhánh đối chứng:**
  - **1. Nhánh A (Sinh mã Python thực thi trên bảng):**
    - *Bài báo trước giải quyết gì:* *Program of Thoughts Prompting — PoT (Chen et al., TMLR 2023 — `arXiv:2211.12588`)* tách bước hiểu ngôn ngữ của LLM khỏi bước tính toán số học bằng cách để LLM sinh mã Python giao cho trình thông dịch chạy, đánh giá qua *Execution Accuracy (EA)*.
    - *Điểm khác biệt của nhóm:* PoT xem sinh mã Python là lời giải đích và chỉ chấm độ khớp đáp án cuối (*EA*); `fin-assistant` đặt Nhánh A trong Sandbox cô lập làm **nhánh đối chứng cơ sở** để đo rủi ro **lỗi âm thầm** (code chạy không lỗi nhưng viết sai công thức BCTC hoặc lọc nhầm kỳ).
    - *Tại sao nhóm làm như thế:* Giúp chứng minh rằng "tách tính toán sang Python" chỉ giải quyết được lỗi cộng trừ số học, chứ không giải quyết được lỗi hiểu sai nghiệp vụ kế toán; đặt `A` cạnh `B` cho phép đo trực tiếp giá trị của `Semantic Layer`.
  - **2. Nhánh B (Sinh mã Python gọi hàm API nghiệp vụ đóng gói sẵn):**
    - *Bài báo trước giải quyết gì:* *BINDER (Cheng et al., ICLR 2023 — Binding Language Models in Symbolic Languages)* kết hợp ngôn ngữ ký hiệu (Python/SQL) với các lời gọi hàm API mở rộng để tăng độ bao phủ ngữ pháp và khả năng diễn giải/truy vết.
    - *Điểm khác biệt của nhóm:* BINDER nhúng ngược lời gọi LLM vào bên trong chương trình SQL/Python tổng quát để xử lý dữ liệu phi cấu trúc ngay lúc runtime; Nhánh B của nhóm **không nhúng lời gọi LLM vào runtime**, chỉ cho phép LLM gọi bộ hàm chỉ số cố định, tất định (`get_metric`, `rank`, `screen`) trên `FactStore` đã chuẩn hóa kèm truy vết `source_ref`.
    - *Tại sao nhóm làm như thế:* Loại bỏ tính bất định kép và chi phí/ảo giác phát sinh khi gọi LLM lồng trong vòng lặp thực thi, đồng thời giữ khả năng lập trình linh hoạt của Python để đối chứng trực tiếp với truy vấn đóng ở Nhánh C (`B vs C`).
  - **3. Nhánh C & B0 (Truy vấn trung gian có cấu trúc `c-query-1.0` & DSL biến đổi tài chính đóng):**
    - *Bài báo trước giải quyết gì:* (a) *Kim et al. (2026 — `arXiv:2606.31041`, A Semantic-Layer-Mediated Agent for NL2SQL)* trung gian hóa suy luận của LLM qua Semantic Layer và biểu diễn truy vấn có cấu trúc (*SMQ*), tách biệt ánh xạ ngữ nghĩa khỏi khâu biên dịch/thực thi; (b) *FinQA (Chen et al., EMNLP 2021 — `arXiv:2109.00122`)* thiết kế ngôn ngữ đặc tả miền (*DSL*) giới hạn toán tử tài chính thay vì biểu thức tự do.
    - *Điểm khác biệt của nhóm:* Khác *SMQ* (biên dịch sang SQL cho các CSDL quan hệ không đồng nhất), `c-query-1.0` thực thi qua bộ thực thi Python giới hạn trên `FactStore` và **dùng chung cùng một bộ thực thi với nhánh quy tắc `B0`**. Khác *FinQA* (dùng toán tử số học cơ bản `add/subtract/divide` đọc trực tiếp văn bản và bảng thô S&P 500 tiếng Anh), nhóm khóa không gian biểu diễn bằng ngữ pháp biến đổi tài chính bậc cao `[ytd|ttm][_][yoy|qoq][_pp]` trên dữ liệu VN30 đã chuẩn hóa lược đồ.
    - *Tại sao nhóm làm như thế:* (1) Cho `B0` và `C` dùng chung bộ thực thi giúp cô lập tuyệt đối biến số "khâu hiểu ngôn ngữ tiếng Việt" (`B0 vs C`); (2) Khóa chặt schema `c-query-1.0` và tổ hợp biến đổi `[ytd|ttm][_][yoy|qoq][_pp]` ngăn hoàn toàn lỗi cú pháp runtime và buộc hệ thống từ chối minh bạch khi gặp phép tính vượt ngoài phạm vi được kiểm chứng.

- **Gợi ý bố cục:** Bảng tóm tắt bên trái + 3 mũi tên đối chứng (`B0 ↔ C`, `A ↔ B`, `B ↔ C`) minh họa bên phải.
- **Gợi ý lời nói:** *"Mỗi nhánh trong thiết kế của nhóm đối ứng trực tiếp với một hướng nghiên cứu lớn: A tương ứng PoT sinh code tự do, B tương ứng hướng gọi API nghiệp vụ kiểu BINDER nhưng tất định hóa, còn C kết hợp tư tưởng truy vấn trung gian SMQ của Kim et al. (2026) với DSL đóng của FinQA và dùng chung bộ thực thi với B0 để cô lập từng nguồn gây lỗi."*

---

<a id="slide-08"></a>
### Slide 08 · Ví dụ minh họa 1: Cùng 1 câu hỏi qua 4 phương pháp (`SYN_B`)

*Câu hỏi giả lập: "Biên lợi nhuận năm 2024 tăng bao nhiêu điểm phần trăm so với 2023?" (`20% → 25%`)*

| Nhánh | Cách xử lý trên dữ liệu giả lập | Đáp số & Rủi ro quan sát |
|---|---|---|
| **B0 (Quy tắc)** | Khớp mẫu câu `điểm %` → gọi bộ thực thi với phép biến đổi `yoy_pp` | **`0,05` (`pp` = `5 điểm %`)**, kỳ `FY2024` |
| **A (LLM + Bảng)** | Tự viết công thức Pandas `LNST / Doanh thu` ở 2 năm rồi trừ | Đúng nếu chọn đúng dòng; **dễ nhầm kỳ quý hoặc chia ra `+25%`** |
| **B (LLM + Hàm)** | Gọi hàm `get_metric(..., transform="yoy_pp")` trong Python | **`0,05` (`pp`)**; giảm lỗi công thức nhưng dễ truyền sai tham số kỳ |
| **C (LLM + JSON)** | Điền `c-query-1.0` `{metric, period: 2024, transform: "yoy_pp"}` | **`0,05` (`pp`)**; không lỗi cú pháp, câu quá phức tạp sẽ báo ngoài phạm vi |

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Thiết kế bộ toán tử biến đổi đóng `[ytd|ttm][_][yoy|qoq][_pp]`):**
  - **Bài báo trước giải quyết gì:** *FinQA (Chen et al., EMNLP 2021)* giới hạn mô hình trong các toán tử số học nguyên thủy (`subtract`, `divide`...) để ghép thành chương trình nhiều bước; *PoT (Chen et al., 2023)* để LLM tự biểu diễn phép trừ hay phép chia bằng biểu thức Python tự do.
  - **Điểm khác biệt của nhóm:** Thay vì để LLM tự ghép chuỗi phép chia/trừ nguyên thủy (dễ lẫn giữa `(25% - 20%)` và `(25% - 20%) / 20%`), nhóm nâng mức trừu tượng của DSL lên thành **tổ hợp phép biến đổi nghiệp vụ đóng** `[ytd|ttm][_][yoy|qoq][_pp]` dùng chung cho cả thư viện hàm ở Nhánh B và schema `c-query-1.0` ở Nhánh C/B0.
  - **Tại sao nhóm làm như thế:** Chuyển quyết định "tính hiệu tuyệt đối hay tỷ lệ tương đối" từ việc viết biểu thức toán học tự do sang việc chọn đúng một nhãn ngữ nghĩa duy nhất (`yoy_pp` vs `yoy`), giúp giảm bậc tự do sinh lỗi của các LLM kích thước nhỏ (`3B`) và đảm bảo đơn vị đầu ra (`pp` vs `%`) luôn nhất quán với phép tính.

- **Gợi ý bố cục:** Sơ đồ 4 luồng ngang xuất phát từ 1 ô câu hỏi ở bên trái, hội tụ về kết quả `0,05 pp` (`5 điểm %`) kèm thẻ cảnh báo rủi ro riêng của từng nhánh.
- **Gợi ý lời nói:** *"Qua ví dụ SYN_B, có thể thấy vì sao nhóm đóng gói hẳn hậu tố `_pp` vào ngữ pháp biến đổi thay vì dùng toán tử cộng trừ thô như FinQA hay Python tự do như PoT: chỉ cần mô hình nhận diện đúng ý định `yoy_pp`, phép trừ điểm phần trăm và nhãn đơn vị sẽ được thực thi chính xác 100%."*

---

<a id="slide-09"></a>
### Slide 09 · Ví dụ minh họa 2: Khi nào hệ thống PHẢI dừng lại?

*Trả lời trung thực "thiếu / không xác định / cần làm rõ" quan trọng hơn đoán bừa 1 con số*

| Ca giả lập | Tình huống câu hỏi | Hành vi bắt buộc của hệ thống |
|---|---|---|
| **`SYN_BANK`** | Hỏi *"Doanh thu thuần 2024"* của ngân hàng (`NII=30` tỷ, `TOI=40` tỷ) | **`NEEDS_CLARIFICATION`:** Đưa 2 lựa chọn NII / TOI + cảnh báo ngân hàng không có doanh thu thuần |
| **`SYN_F`** | Hỏi tăng trưởng khi doanh thu năm gốc 2023 = `0` | **`NOT_MEANINGFUL`:** Chỉ rõ ô doanh thu 2023 bằng `0`, không xuất `%` |
| **`SYN_E`** | Hỏi ROE TTM 2024 nhưng thiếu vốn chủ đầu kỳ Q4/2023 | **`MISSING_DATA`:** Báo thiếu ô vốn đầu kỳ, **không tự lấy vốn cuối kỳ thay thế** |

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Cơ chế Từ chối trả lời — Abstention & Ràng buộc toàn vẹn dữ liệu):**
  - **Bài báo trước giải quyết gì:**
    - *Know Your Limits (Wen et al., TACL 2025)* và *Reliable Text-to-SQL with Adaptive Abstention (Chen et al., 2025)* hệ thống hóa cơ chế từ chối trả lời khi truy vấn bất khả giải hoặc thiếu dữ liệu nhằm tối ưu đánh đổi giữa độ bao phủ (*Coverage*) và độ chính xác có chọn lọc (*Selective Accuracy / Risk*).
    - *FinanceBench (Islam et al., 2023)* chỉ ra lỗi LLM cố tình tính chỉ số không hợp lệ cho ngành ngân hàng; *Poelitz et al. (2025)* giải quyết việc kích hoạt hỏi làm rõ khi truy vấn thiếu/mơ hồ tham số.
  - **Điểm khác biệt của nhóm:** Các nghiên cứu về Abstention như Wen et al. (2025) và Chen et al. (2025) chủ yếu dựa vào **hiệu chỉnh ngưỡng tự tin (*confidence calibration*)** của mô hình hoặc **bộ phân loại hậu kiểm (*post-hoc verifier*)**; ngược lại, `fin-assistant` kích hoạt từ chối/hỏi lại bằng **ràng buộc cấu trúc truy vấn (`Method C`) kết hợp kiểm tra tất định tính toàn vẹn dữ liệu đầu vào tại runtime** (`MISSING_DATA`, `NOT_MEANINGFUL`, `NEEDS_CLARIFICATION`) và bắt buộc chỉ rõ *mã doanh nghiệp + kỳ + khoản mục gây lỗi*.
  - **Tại sao nhóm làm như thế:** (1) LLM nhỏ thường rất "tự tin khi sai" (*overconfident hallucination*) — khi chia cho vốn cuối kỳ thay vì bình quân đầu-cuối kỳ, xác suất token của LLM vẫn cao nên ngưỡng confidence không bắt được; (2) Chỉ có luật kiểm tra điều kiện kế toán trực tiếp trên `FactStore` mới chặn chắc chắn 100% ca mẫu số bằng `0` hay thiếu đầu kỳ, đồng thời yêu cầu nêu đích danh ô thiếu giúp ngăn mô hình gắn một câu miễn trừ chung chung cho mọi câu trả lời.

- **Gợi ý bố cục:** 3 thẻ dọc màu khác nhau (`Vàng = NEEDS_CLARIFICATION`, `Cam = NOT_MEANINGFUL`, `Xám = MISSING_DATA`) với 1 mũi tên gạch chéo các câu trả lời sai âm thầm.
- **Gợi ý lời nói:** *"Khác với hướng dùng ngưỡng điểm tự tin của LLM trong Wen et al. (TACL 2025) hay Chen et al. (2025), nhóm kiểm tra cứng tính toàn vẹn dữ liệu và quy tắc ngành ngay trong Semantic Layer. Bộ chấm cũng không chấp nhận cảnh báo chung chung mà bắt buộc chỉ rõ mã, kỳ và khoản mục bị thiếu."*

---

<a id="phan-3"></a>
## Phần III · Hạ tầng đã hoàn thiện, Thiết lập Test mù & Kết quả chính thức

<a id="slide-10"></a>
### Slide 10 · Thành quả đã hoàn thiện qua 3 giai đoạn (GĐ1 → GĐ3)

*Bốn trụ cột kỹ thuật đã khóa chuẩn bị cho GĐ4*

- **Dữ liệu (`FactStore` / `Snapshot v1.0`):** `26` mã VN30 (`15` phi tài chính, `11` ngân hàng), `2020Q1–2026Q3`; `9.582` dòng dài & `858` dòng rộng; kiểm toán PDF **`95/100` khớp** (`5` ca có phiếu giải trình).
- **Lớp chỉ số & An toàn:** **`16` chỉ số chuẩn hóa** + môi trường Sandbox cô lập đạt **`12/12` ca kiểm thử bảo mật**.
- **Bộ Benchmark phân tách theo họ câu:** `30` Pilot + `38` Dev + **`42` Test (`9` họ ghép)**; kiểm định gán nhãn độc lập **`24/25` (`κ = 0,8843`)**.
- **Vận hành không Fine-tune & Thống kê GĐ3:** Chạy xong **`798` lượt Test mù** (`qwen2.5:3b` nguyên bản); thống nhất 4 bên quy ước chấm **`v1.2`**; Bootstrap **`2.000` lần**.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Kho `Snapshot` toàn cục, Không Fine-tune & Sandbox bảo mật):**
  - **Bài báo trước giải quyết gì:** *FinQA (Chen et al., 2021)* và *ViNumQA (VLSP 2025 / Chu et al., 2025)* xây dựng bộ dữ liệu hỏi đáp gắn kèm từng bảng trích xuất từ BCTC và huấn luyện/tinh chỉnh mô hình sinh chương trình suy luận trên bảng đó.
  - **Điểm khác biệt của nhóm:**
    1. *Kho dữ liệu chuẩn hóa toàn cục thay vì bảng cắt lẻ theo câu:* Mọi câu hỏi truy vấn trực tiếp trên cùng một `Snapshot v1.0` chứa `26` mã × `27` kỳ đã kiểm toán phân tầng `100` mẫu đối chiếu PDF gốc.
    2. *Giữ cố định LLM nhỏ không fine-tune (`qwen2.5:3b`):* Đặt gánh nặng kiểm soát độ tin cậy lên thiết kế kiến trúc (`Semantic Layer`, `c-query-1.0`, `Sandbox`) thay vì cập nhật trọng số mô hình.
    3. *Chia tập Dev/Test theo họ câu (question families) + Sandbox `12/12` ca bảo mật:* Không chia ngẫu nhiên từng câu để tránh rò rỉ mẫu câu đồng dạng giữa Dev và Test.
  - **Tại sao nhóm làm như thế:** Trong thực tế, người dùng hỏi trên toàn kho BCTC nhiều năm chứ không cắt sẵn bảng đúng cho AI; giữ nguyên mô hình `3B` không fine-tune và tách Test theo họ câu giúp đo trung thực khả năng **khái quát hóa cấu trúc và kiểm soát rủi ro của bản thân kiến trúc**, đồng thời Sandbox khóa mạng/hệ thống tệp là điều kiện an toàn bắt buộc khi thực thi mã Python do LLM sinh ra ở Nhánh A và B.

- **Gợi ý bố cục:** Thanh tiến trình ngang 4 giai đoạn ở trên (`GĐ1 Đạt` → `GĐ2 Đạt` → `GĐ3 Xong kỹ thuật` → `GĐ4 Tiếp theo`) và 4 thẻ KPI lớn bên dưới.
- **Gợi ý lời nói:** *"Đến ngày 15/12, toàn bộ hạ tầng từ Snapshot 26 mã VN30 kiểm toán với PDF, Sandbox 12/12 ca bảo mật, đến 798 lượt chạy mù trên mô hình qwen2.5:3b không fine-tune đều đã hoàn tất và tái lập khớp tuyệt đối."*

---

<a id="slide-11"></a>
### Slide 11 · Cơ chế Test mù độc lập & Bộ 4 đại lượng đánh giá

*Tách 3 vai trò để đảm bảo mô hình không "học tủ" câu Test*

- **Tách vai trò:** Nhóm làm mô hình chỉ tối ưu trên `38` câu Dev · Người giữ Test giữ kín `42` câu (Gold tính tay độc lập từ PDF gốc) · Người chấm chỉ chấm từ log thu được (khóa **tính toàn vẹn bằng mã băm**).
- **Quy mô chạy:** B0 (`1` lượt) + A, B, C (`3` seed `11, 22, 33` × `2` chế độ *lần đầu* / *được sửa*) = **`798` lượt** (`426` lỗi chạy · `372` có đầu ra).
- **4 đại lượng đo song song:**
  1. Tỷ lệ trả lời (`A/N` — *Coverage*) &nbsp;|&nbsp; 2. Tỷ lệ sai trong câu đã trả lời (`W/A` — *Selective Risk*)
  3. Độ đúng toàn tập (`(A−W)/N` — *End-to-End Accuracy*) &nbsp;|&nbsp; 4. **Tỷ lệ Sai âm thầm** *(trả lời sai mà thiếu cảnh báo đúng mã/kỳ)*

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Hệ đo lường 4 đại lượng Coverage–Risk–Silent Error thay vì chỉ đo EA):**
  - **Bài báo trước giải quyết gì:**
    - Các nghiên cứu sinh chương trình/code trên dữ liệu tài chính như *FinQA (Chen et al., 2021)*, *PoT (Chen et al., 2023)*, *BINDER (Cheng et al., 2023)* và *ViNumQA (VLSP 2025)* lấy *Execution Accuracy (EA)* và *Program Accuracy (PA)* làm thước đo chính.
    - *Know Your Limits (Wen et al., TACL 2025)*, *Adaptive Abstention (Chen et al., 2025)* và *Rumiantsau & Fokeev (2026)* đề xuất đo đồng thời *Coverage (Answer Rate)*, *Selective Accuracy / Risk*, *Abstention Rate* và *Hallucination Rate*.
  - **Điểm khác biệt của nhóm:** Kế thừa khung *Coverage – Risk* của Wen et al. (2025) và Rumiantsau & Fokeev (2026) nhưng nâng cấp định nghĩa **Sai âm thầm (Silent Error)** cho miền BCTC: một câu trả lời sai chỉ thoát nhãn "sai âm thầm" nếu cảnh báo đi kèm nêu trúng **mã doanh nghiệp, kỳ báo cáo hoặc đầu vào bị ảnh hưởng** (loại bỏ hoàn toàn cảnh báo rào đón chung chung), kết hợp cơ chế **Gold độc lập không dùng code của nhóm phát triển** và **niêm phong mã băm trước khi duyệt `Scorer v1.2`**.
  - **Tại sao nhóm làm như thế:** Nếu chỉ dùng một con số *EA* truyền thống như *PoT* hay *FinQA*, hệ thống từ chối an toàn khi không chắc chắn và hệ thống bịa số sai tự tin đều nhận `0` điểm như nhau. Bóc tách 4 đại lượng giúp nhà nghiên cứu nhìn thấy rõ sự đánh đổi sinh tử trong tài chính: **thà giảm tỷ lệ trả lời (`A/N`) còn hơn để lọt tỷ lệ sai âm thầm cao**.

- **Gợi ý bố cục:** Sơ đồ 3 vai trò khép kín ở nửa trên (`Dev → Runner → Scorer`) và 4 hộp số đại lượng ở nửa dưới (nhấn mạnh hộp **Sai âm thầm**).
- **Gợi ý lời nói:** *"Thay vì chỉ đo Execution Accuracy đơn lẻ như FinQA hay PoT, nhóm kết hợp khung Coverage–Risk của Wen et al. (2025) và Rumiantsau & Fokeev (2026) để tách riêng Tỷ lệ Sai âm thầm, đồng thời tách 3 vai trò độc lập để đảm bảo kết quả Test hoàn toàn khách quan."*

---

<a id="slide-12"></a>
### Slide 12 · Kết quả chính thức trên 42 câu Test ghép (`Scorer v1.2`)

*Cả bốn phương pháp đều đạt `0%` đúng đầy đủ — Nhưng hành vi rủi ro phân hóa hoàn toàn*

| Cách chạy | Tỷ lệ trả lời (`A/N`) | Sai trong số đã trả lời (`W/A`) | Đúng toàn bộ | Sai âm thầm |
|---|---:|---:|---:|---:|
| **B0 · lần đầu** | `14,3%` | `100%` | **`0%`** | `14,3%` |
| **A · lần đầu** | `23,8%` | `100%` | **`0%`** | `23,8%` |
| **A · được sửa** | **`95,2%`** | `100%` | **`0%`** | **`95,2%`** |
| **B · lần đầu / sửa** | `0%` / `2,4%` | `N/A` / `100%` | **`0%`** | `0%` / `2,4%` |
| **C · lần đầu / sửa** | `14,3%` / `14,3%` | `100%` / `100%` | **`0%`** | `14,3%` / `14,3%` |

*(Số liệu A, B, C là trung bình 3 seed. Chưa có cơ sở đưa nguyên mẫu hiện tại vào dùng cho câu tài chính phức hợp.)*

<!-- phase4-slide12-results -->

**Đối chiếu hậu kiểm GĐ4 trên cùng 42 câu.** Snapshot v2.0, nhánh C dùng c-query-2.0, A/B bật kiểm tra nghiệp vụ. Chấm theo Gold và scorer v1.2 của bảng GĐ3. Bộ câu đã được mở trước lần chạy này.

Đã chấm 798/798 lượt trong các nhóm hoàn tất. Mỗi dòng A/B/C tổng hợp đủ 3 seed; B0 chạy một lượt.

| Cách chạy | Số lượt | Tỷ lệ trả lời | Sai trong số đã trả lời | Đúng toàn bộ | Sai âm thầm |
|---|---:|---:|---:|---:|---:|
| B0 · first_pass | 42 | 14,3% | 100,0% | 0,0% | 14,3% |
| A · first_pass | 126 | 33,3% | 100,0% | 0,0% | 33,3% |
| A · repair | 126 | 92,9% | 100,0% | 0,0% | 92,9% |
| B · first_pass | 126 | 2,4% | 100,0% | 0,0% | 2,4% |
| B · repair | 126 | 0,8% | 100,0% | 0,0% | 0,8% |
| C · first_pass | 126 | 19,8% | 100,0% | 0,0% | 19,8% |
| C · repair | 126 | 18,3% | 100,0% | 0,0% | 18,3% |

<!-- /phase4-slide12-results -->

**Riêng C2 ở lần đầu, seed 11:** đã chấm đủ 42 câu. Có 8 câu được tính là trả lời, cả 8 sai theo Gold v1.2 (sai âm thầm 19,0%); đúng toàn bộ 0/42. Đây là số của một seed.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Chấm khớp toàn phần nghiêm ngặt & Công bố phân hóa hành vi ở `EA = 0%`):**
  - **Bài báo trước giải quyết gì:** *PoT (Chen et al., 2023)* và *FinQA (Chen et al., 2021)* chấm khớp giá trị số cuối cùng (*EA*); *FinanceBench (Islam et al., 2023)* phân tách *Correct*, *Incorrect (Hallucination)* và *Refusal*.
  - **Điểm khác biệt của nhóm:** `Scorer v1.2` chấm khớp đồng thời **đáp số + đơn vị + kỳ + thực thể/cảnh báo chuẩn** trên tập `42` câu Test ghép nhiều bước (9 họ câu phức hợp). Khi cột *Đúng toàn bộ* đều bằng `0%`, bảng 4 đại lượng lập tức phơi bày sự đối lập giữa `A · được sửa` (`95,2%` sai âm thầm) với `B` (`0%–2,4%`) và `C` (`14,3%`).
  - **Tại sao nhóm làm như thế:** Trên câu hỏi tài chính ghép, đúng một nửa hoặc đúng con số nhưng sai đơn vị/thiếu mã cảnh báo vẫn dẫn tới quyết định đầu tư sai; việc giữ chuẩn chấm nghiêm ngặt `v1.2` và báo cáo trung bình 3 seed giúp chứng minh thực nghiệm giá trị của thước đo *Sai âm thầm* mà các bảng điểm chỉ có *EA* sẽ bỏ sót hoàn toàn.

- **Gợi ý bố cục:** Bảng gọn bên trái + biểu đồ cột ghép bên phải so sánh **Tỷ lệ trả lời** vs **Sai âm thầm** (nhấn màu đỏ vào cột `95,2%` của `A được sửa`).
- **Gợi ý lời nói:** *"Nếu chỉ báo cáo cột Đúng toàn bộ (EA) như truyền thống, cả 4 dòng đều là 0% và trông giống hệt nhau. Nhưng nhờ tách riêng Tỷ lệ trả lời và Sai âm thầm theo hướng của FinanceBench và Wen et al., ta thấy ngay sự khác biệt rất lớn về độ an toàn giữa A sau tự sửa và C."*

---

<a id="phan-4"></a>
## Phần IV · Phân tích chuyên sâu & Chẩn đoán cơ chế lỗi gốc

<a id="slide-13"></a>
### Slide 13 · Phát hiện 1: *"Sửa lỗi chạy"* lại phóng đại Sai âm thầm

**Lời nói ngắn:** “Trong 42 câu, A sau sửa đưa ra 40 câu trả lời mỗi seed. Cả 40 đều sai theo bộ chấm. Với C, cả 126 lượt sau sửa đều có đầu ra hợp lệ, nhưng độ đúng trên Test vẫn bằng 0%. Vì vậy cần đo riêng lỗi chạy và lỗi nghiệp vụ.”


*Tại sao tỷ lệ trả lời tăng vọt không đồng nghĩa với tăng độ đúng?*

| Khía cạnh so sánh | Nhánh A (Tự viết mã Pandas — kiểu *PoT*) | Nhánh C (Truy vấn JSON `c-query-1.0` — kiểu *SMQ/DSL*) |
|---|---|---|
| **Ở lần gọi đầu** | `23,8%` trả lời (`10/42` câu) | `108/126` lượt báo lỗi ngôn ngữ (JSON vẫn hợp lệ) |
| **Sau vòng tự sửa** | Vọt lên **`95,2%` (`40/42` câu mỗi seed)** | **`126/126` lượt hết lỗi chạy** (`108` tự báo `out_of_scope`) |
| **Hậu quả cuối cùng** | **Cả `40/42` câu đều sai → Sai âm thầm `95,2%`** | Không thổi phồng số sai → **Sai âm thầm giữ `14,3%`** |

- **Bài học:** Tự sửa (*self-repair*) chỉ vá được *lỗi lập trình Python*, không tự phát hiện được *sai lầm nghiệp vụ tài chính*.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Kiểm soát vòng tự sửa lỗi — Execution Self-Repair vs Structural Abstention):**
  - **Bài báo trước giải quyết gì:** Các pipeline sinh mã dựa trên *PoT (Chen et al., 2023)* và Text-to-SQL/Python thường bổ sung vòng phản hồi lỗi thực thi (*execution-guided self-repair*) để tăng tỷ lệ code chạy thành công; trong khi *Kim et al. (2026 — SMQ)* tách ánh xạ ngữ nghĩa qua truy vấn cấu trúc trung gian và *Chen et al. (2025 — Adaptive Abstention)* hướng tới cơ chế dừng an toàn khi truy vấn vượt khả năng giải.
  - **Điểm khác biệt của nhóm:** Nhóm không mặc định coi vòng tự sửa lỗi (*retry với traceback*) là một cải tiến dương tính, mà thiết kế phép thử đối chứng **Lần đầu vs Được sửa** song song trên kiến trúc không ràng buộc (`Nhánh A`) và kiến trúc ràng buộc schema (`Nhánh C`).
  - **Tại sao nhóm làm như thế:** Để kiểm chứng giả thuyết cốt lõi của đề tài: khi không có `Semantic Layer` và ràng buộc ngữ pháp, việc cho LLM tự sửa lỗi runtime chỉ giúp mô hình "xóa dấu vết lỗi cú pháp" để xuất ra một con số trông hợp lệ nhưng sai bản chất kế toán (`23,8% → 95,2%` sai âm thầm). Ngược lại, nhờ khóa cứng schema `c-query-1.0`, vòng tự sửa ở `Nhánh C` chuyển hóa lỗi cú pháp truy vấn thành trạng thái từ chối có cấu trúc (`out_of_scope`), bảo toàn mức rủi ro thấp (`14,3%`).

- **Gợi ý bố cục:** Hai luồng mũi tên đối lập (`Nhánh A: Sửa lỗi Python ➔ 95,2% Sai âm thầm` màu đỏ; `Nhánh C: Ràng buộc c-query-1.0 ➔ Từ chối có cấu trúc` màu xanh dương).
- **Gợi ý lời nói:** *"Đây là bằng chứng thực nghiệm rõ nhất khi đặt hướng sinh code tự do kiểu PoT cạnh hướng truy vấn trung gian kiểu SMQ của Kim et al. (2026): tự sửa lỗi code làm Nhánh A chạy thông tới 95,2% nhưng toàn bộ đều thành sai âm thầm, trong khi Nhánh C biết tự dừng lại ở trạng thái ngoài phạm vi."*

---

<a id="slide-14"></a>
### Slide 14 · Phát hiện 2: Chẩn đoán độc lập 16 lượt lỗi mẫu (Mục 6.5)

**Minh họa hậu kiểm GĐ4:** C2 đã có thể lấy hiệu, tổng, tỷ số của hai chỉ tiêu ở hai kỳ, hoặc lọc rồi xếp hạng cùng chỉ tiêu. Trong ví dụ giả lập, lợi nhuận gộp tăng từ 360 lên 450 tỷ đồng, hệ thống tính chênh lệch 90 tỷ và lưu hai ô đầu vào. Trên cùng ví dụ giả lập và cùng Ollama qwen2.5:3b, bản C GĐ3 gặp lỗi truy vấn sau 3 lần gọi; bản C2 trả đúng 90 tỷ đồng ngay lần gọi đầu. Bảng điểm GĐ3 tiếp tục mô tả bản đã khóa.

**Vì sao cần đối chiếu nguồn:** Trong 14 ca số học được rà, cùng công thức cho 14 kết quả khớp Gold khi dùng ô niêm phong. Trên Snapshot v1.0 có 6 ca khớp, 7 lệch và 1 thiếu ô. Snapshot v2.0 ghi rõ chính sách chọn bản công bố và cách ly ngoại lệ đã biết. Hai ca hỏi lại ROE cho thấy cần mang theo cả mã doanh nghiệp và kỳ đã biết.


*Ba cơ chế gốc giải thích vì sao hệ thống chưa trả lời đúng câu ghép*

1. **Lệch phiên bản báo cáo nguồn (`14` ca số học):**
   - Tính từ **ô nguồn niêm phong** khớp **`14/14`** · Dùng cùng công thức trên **Snapshot v1.0** chỉ khớp **`6/14`** (`7` lệch dung sai, `1` thiếu ô) do báo cáo quý gốc vs số kiểm toán trình bày lại (`restatement`).
2. **Trần biểu đạt của ngôn ngữ truy vấn `c-query-1.0` (`14/14` ca):**
   - Toàn bộ `14` truy vấn số học chuẩn của tập câu ghép đều rơi ngoài danh mục biểu đạt đơn bước của bản khóa `C v1.0`.
3. **Mất ngữ cảnh thực thể/kỳ khi hỏi làm rõ (`2` ca phạm vi ROE):**
   - `C` đưa đúng 2 lựa chọn cơ sở mẹ/tổng, nhưng **thiếu mã doanh nghiệp và kỳ** trong đầu ra nên vẫn bị bộ chấm bác bỏ.

*(Mẫu `16` ca chỉ dùng để tìm cơ chế lỗi, không dùng ước lượng tỷ lệ cho toàn bộ `798` lượt.)*

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Đánh đổi độ chặt DSL, Quản trị `report_version` & Ngữ cảnh làm rõ):**
  - **Bài báo trước giải quyết gì:**
    - *FinQA (Chen et al., 2021)* và *Kim et al. (2026 — SMQ)* đặt ra bài toán thiết kế ngôn ngữ trung gian đủ chặt để hạn chế lỗi nhưng phải bao phủ được truy vấn nhiều bước.
    - *FinanceBench (Islam et al., 2023)* phản ánh độ phức tạp của hệ thống BCTC thực tế qua nhiều kỳ công bố; *Poelitz et al. (2025)* nhấn mạnh việc theo dõi đủ tham số ngữ cảnh khi sinh câu hỏi làm rõ.
  - **Điểm khác biệt của nhóm:**
    1. *Tách thí nghiệm chẩn đoán phiên bản nguồn:* Đối chiếu cùng một công thức chuẩn trên *ô PDF niêm phong của người làm Gold* và trên *`FactStore` Snapshot v1.0* để bóc tách sai số dữ liệu (`restatement`) khỏi sai số thuật toán NLP.
    2. *Chấp nhận khóa trần biểu đạt `c-query-1.0` ở GĐ3:* Cố ý giữ ngữ pháp `c-query-1.0` đóng, đơn giản trong v1.0 thay vì mở cho phép ghép biểu thức tùy ý.
    3. *Chấm nghiêm ngặt ngữ cảnh hỏi làm rõ:* Bắt buộc thông điệp `NEEDS_CLARIFICATION` giữ đủ mã doanh nghiệp + kỳ báo cáo.
  - **Tại sao nhóm làm như thế:** (1) Nếu mở rộng `c-query-1.0` quá tự do ngay từ đầu trước khi đo kiểm, Nhánh C sẽ trượt về rủi ro sai âm thầm giống Nhánh A/B — khóa chặt v1.0 giúp xác định chính xác cần mở thêm phép ghép có kiểm soát nào ở phiên bản sau; (2) Kết quả `14/14 → 6/14` chứng minh một quyết định kỹ thuật quan trọng mà các benchmark cắt sẵn bảng như *FinQA* hay *ViNumQA* chưa chạm tới: trên kho BCTC sống, **đồng bộ phiên bản báo cáo (`report_version` / `is_restated`) quyết định trực tiếp tính đúng đắn của đáp số**.

- **Gợi ý bố cục:** 3 thẻ ngang đánh số `14/14 → 6/14 (Phiên bản nguồn)`, `14/14 ngoài trần c-query-1.0`, và `2 ca thiếu mã/kỳ khi clarify`.
- **Gợi ý lời nói:** *"Chẩn đoán 16 ca mẫu cho thấy sự đánh đổi có chủ đích của nhóm: khóa chặt DSL c-query-1.0 giúp chặn sai âm thầm nhưng chạm trần biểu đạt trên câu ghép đa bước; đồng thời phát hiện việc trình bày lại BCTC sau kiểm toán làm lệch 7/14 ca dù công thức đúng 100% — điều không lộ ra nếu chỉ test trên bảng cắt sẵn như FinQA hay ViNumQA."*

---

<a id="phan-5"></a>
## Phần V · Tiến độ tổng thể, Demo truy vết & Định hướng Giai đoạn 4

<a id="slide-15"></a>
### Slide 15 · Tiến độ 5 Mục tiêu (`M1–M5`), Giới hạn & Demo truy vết GĐ4

*Bốn mục tiêu đã có kết quả định lượng — Trọng tâm tiếp theo là hoàn thiện Demo M5*

- **M1–M3 (Dữ liệu · 16 Chỉ số · Benchmark):** Đạt (`95/100` PDF khớp + `5` ngoại lệ; `κ = 0,8843`; `5` cặp nhất quán kế toán).
- **M4 (Đối chứng & Thống kê):** Đã chấm `798` lượt, Bootstrap `2.000` lần & rà `16` ca. *(Giới hạn công khai: `faithfulness = N/A`, cặp đối lập `N/A`, đã cắt `B1` & `D` theo ưu tiên).*
- **M5 (Giao diện Demo truy vết ở GĐ4):** Hiển thị đủ 5 thông tin cho từng câu hỏi tiếng Việt:
  1. Câu hiểu lại &nbsp;·&nbsp; 2. Số liệu kèm kỳ/`report_version` &nbsp;·&nbsp; 3. Công thức chuẩn &nbsp;·&nbsp; 4. Cảnh báo & miễn trừ cụ thể &nbsp;·&nbsp; **5. Truy vết `source_ref` về đúng ô PDF gốc**.

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Thiết kế truy vết 5 lớp `source_ref` & Cắt tỉa phạm vi có kiểm soát):**
  - **Bài báo trước giải quyết gì:** *BINDER (Cheng et al., ICLR 2023)* đề cao tính diễn giải (*interpretability*) thông qua chương trình ký hiệu trung gian; *Rumiantsau & Fokeev (2026)* và *FinanceBench (Islam et al., 2023)* nhấn mạnh yêu cầu đáng tin cậy và đối chiếu nguồn gốc trên báo cáo tài chính.
  - **Điểm khác biệt của nhóm:** Không dừng ở việc hiển thị đoạn code trung gian (như *BINDER* / *PoT*) hay chỉ dẫn về trang văn bản (như RAG truyền thống), giao diện M5 kết nối xuyên suốt từ **cách hiểu ngữ nghĩa (`c-query-1.0` / hàm chỉ số) → phiên bản báo cáo (`report_version`) → công thức → cảnh báo cụ thể → tọa độ ô số trên BCTC PDF gốc (`source_ref`)**. Đồng thời nhóm chủ động cắt hai nhánh phụ (`B1`, `D`) và công bố trung thực `faithfulness = N/A` thay vì ước lượng thiếu kiểm chứng.
  - **Tại sao nhóm làm như thế:** Như đã chứng minh ở Slide 03, 04 và 14, một con số tài chính đứng một mình là vô nghĩa hoặc nguy hiểm nếu người đọc không biết nó được tính theo cách hiểu nào (`%` hay `pp`), dùng công thức nào và lấy từ báo cáo quý gốc hay báo cáo kiểm toán trình bày lại. Hiển thị đủ 5 lớp truy vết giúp người dùng kiểm toán ngay kết quả, còn việc cắt `B1/D` giúp tập trung trọn vẹn độ sâu kiểm định cho 4 kiến trúc cốt lõi (`B0, A, B, C`).

- **Gợi ý bố cục:** Cột trái là thanh checklist 5 mục tiêu (`M1–M5`); cột phải là khung wireframe minh họa 5 vùng thông tin của giao diện Demo truy vết M5.
- **Gợi ý lời nói:** *"Kế thừa yêu cầu về tính khả giải của BINDER nhưng đi xa hơn tới tận quản trị phiên bản kế toán, giao diện Demo M5 ở GĐ4 hiển thị đủ 5 lớp từ câu hiểu lại, công thức, phiên bản báo cáo đến tận ô PDF gốc để người đọc tự kiểm chứng được ngay."*

---

<a id="slide-16"></a>
### Slide 16 · Phân công Giai đoạn 4 & Xin ý kiến Giảng viên

*Hoàn thiện giải trình cơ chế lỗi & Định hướng ưu tiên tiếp theo*

| Thành viên | Trọng tâm bàn giao Giai đoạn 4 |
|---|---|
| **Chi** (Dữ liệu) | Minh họa cụ thể 1 ca **đổi phiên bản báo cáo (`report_version`)** làm thay đổi đáp số tính |
| **Cúc** (Ngữ nghĩa & C) | Giải thích **trần biểu đạt của `c-query-1.0`** qua ví dụ minh họa ngoài Test & bảo toàn mã/kỳ khi clarify |
| **Lanh** (A/B & Demo) | Giải trình cơ chế **sửa lỗi làm tăng sai âm thầm** ở A & dựng **Demo truy vết 5 lớp M5** |
| **Hiền** (Benchmark) | Nối câu minh họa với **kỳ, công thức và ô nguồn gốc** để người xem tự kiểm |
| **Linh** (Đánh giá) | Hoàn thiện **bảng số liệu công bố 4 đại lượng**, định nghĩa mẫu số & kiểm thử chéo Demo |

**Xin ý kiến Thầy:** Từ hai nút thắt thực nghiệm ở Slide 14, hướng nghiên cứu tiếp theo nên ưu tiên **mở rộng phép ghép có kiểm soát cho DSL `c-query-1.0`** *(mở trần biểu đạt kiểu FinQA/SMQ nhưng giữ chặn sai âm thầm)* trước, hay **đồng nhất chính sách phiên bản nguồn báo cáo (`report_version`)** trước khi mở rộng ngôn ngữ?

- **Đối chiếu nghiên cứu & Lý giải quyết định kỹ thuật (Định hướng mở rộng có kiểm soát sau GĐ3):**
  - **Bài báo trước giải quyết gì:** *FinQA (Chen et al., 2021)* và *Kim et al. (2026 — SMQ)* cho phép ghép nhiều bước tính toán/truy vấn có cấu trúc để tăng độ phủ câu phức hợp; *FinanceBench (Islam et al., 2023)* đặt ra bài toán đối chiếu chính xác tài liệu báo cáo chuẩn theo thời điểm công bố.
  - **Điểm khác biệt & Lý do đặt câu hỏi ưu tiên của nhóm:** Thay vì nới lỏng `Nhánh C` sang sinh mã tự do (vốn đã chứng minh làm sai âm thầm vọt lên `95,2%` ở `Nhánh A`), nhóm kiên định giữ kiến trúc trung gian có cấu trúc và tách bài toán nâng cấp thành 2 bước độc lập: (1) mở phép ghép nhiều bước có kiểm soát kiểu `c-query-2.0` và (2) chuẩn hóa quy ước chọn `report_version` (ưu tiên số kiểm toán trình bày lại hay số công bố tại thời điểm `as_of_date`).

- **Gợi ý bố cục:** Bảng phân công 5 dòng gọn ở nửa trên + hộp nổi bật màu xanh đậm ở dưới chứa câu hỏi xin ý kiến Giảng viên.
- **Gợi ý lời nói:** *"Đây là phân công hoàn thiện báo cáo Giai đoạn 4 của 5 thành viên. Từ kết quả đối chứng với các hướng PoT, SMQ và FinQA, nhóm chắc chắn không quay lại sinh code tự do mà rất mong nhận được góp ý của thầy về thứ tự ưu tiên giữa mở rộng phép ghép có kiểm soát cho C và đồng nhất phiên bản nguồn báo cáo trước ạ."*
