# Báo cáo Tiến độ Dự án: Trợ lý Hỏi Đáp Dữ liệu Tài chính Tiếng Việt (VN30)

- **Nhóm thực hiện:** Nhóm NLP (5 thành viên: Chi, Cúc, Lanh, Hiền, Linh)
- **Báo cáo gửi:** Giảng viên hướng dẫn
- **Ngày báo cáo:** 15/12/2026
- **Mốc tiến độ:** Hoàn thành phần kỹ thuật Giai đoạn 1–3 (đã mở niêm phong nội bộ bảng điểm Test mù, đang hoàn tất ký biên bản nghiệm thu GĐ3 để chuyển sang Giai đoạn 4)

---

## Tóm tắt điều hành (Executive Summary)

1. **Câu hỏi nghiên cứu & mục tiêu:** Khi người dùng đặt câu hỏi tài chính tiếng Việt đòi hỏi **tính toán nhiều bước** trên báo cáo tài chính doanh nghiệp Việt Nam (VN30), việc giao cho AI tự viết mã xử lý bảng, tự gọi hàm tài chính chuẩn hóa, hay điền vào một truy vấn cấu trúc có sẵn sẽ dẫn tới những kiểu sai lệch nào — đặc biệt là lỗi **"sai âm thầm"** (trả ra con số có vẻ hợp lý nhưng sai kỳ, sai đơn vị hoặc sai phạm vi cổ đông mà không hề cảnh báo)?
2. **Những gì nhóm đã xây dựng hoàn chỉnh đến GĐ3:**
   - **Kho dữ liệu chuẩn hóa chung (Snapshot v1.0):** 26 mã VN30 đủ điều kiện (`15` doanh nghiệp phi tài chính, `11` ngân hàng) từ 2020Q1 đến 2026Q3 (`9.582` dòng dạng dài và `858` dòng dạng rộng), đã kiểm toán độc lập 100 mẫu phân tầng đối chiếu báo cáo PDF gốc (`95/100` khớp bản gốc ban đầu, `5` ca ngoại lệ có phiếu giải trình).
   - **Lớp ngữ nghĩa tài chính chuẩn hóa (16 chỉ số chuẩn) & Môi trường thực thi an toàn (Sandbox):** Đóng gói các quy tắc đặc thù kế toán Việt Nam và kiểm thử an toàn cô lập (`12/12` ca kiểm thử đạt).
   - **Bộ Benchmark & Hệ thống đánh giá tách biệt vai trò:** Gồm `30` câu Pilot, `38` câu Phát triển (Dev) và `42` câu Test phức hợp thuộc `9` họ nhiệm vụ được niêm phong cùng đáp án chuẩn (`Cohen's κ = 0,8843` trên mẫu kiểm độc lập).
   - **Vận hành thí nghiệm đối chứng mù `798` lượt chạy:** Đánh giá công bằng 4 phương pháp (`B0`, `A`, `B`, `C`) trên mô hình ngôn ngữ `qwen2.5:3b` (3 seed ngẫu nhiên × 2 chế độ *lần đầu* và *tự sửa*), Bootstrap `2.000` lần theo họ câu và rà soát chẩn đoán độc lập `16` ca lỗi mẫu.
3. **Phát hiện cốt lõi từ kết quả Test mù GĐ3:**
   - Trên tập `42` câu ghép phức hợp hiện tại, **cả 4 phương pháp đều đạt `0%` đúng toàn diện** theo bộ tiêu chí đầy đủ.
   - Phát hiện đáng chú ý nhất là sự tách biệt giữa **"hệ thống chạy ra một con số"** và **"trả lời đúng yêu cầu"**: ở nhánh cho AI tự viết mã (Phương pháp A), cơ chế tự sửa lỗi giúp tỷ lệ ra câu trả lời tăng vọt từ **`23,8%` lên `95,2%`**, nhưng **tỷ lệ trả lời sai âm thầm cũng tăng tương ứng lên `95,2%`**.
   - Từ chẩn đoán `16` ca lỗi mẫu, nhóm chỉ ra 3 nguyên nhân gốc cần giải quyết: *(i)* giới hạn biểu đạt phép ghép có kiểm soát, *(ii)* đánh mất ngữ cảnh (mã doanh nghiệp, kỳ báo cáo) khi hệ thống hỏi làm rõ, và *(iii)* khác biệt phiên bản số liệu giữa báo cáo quý công bố ban đầu với số kiểm toán/trình bày lại.

---

## 1. Bài toán thực tế, Động lực nghiên cứu & Đối chiếu sản phẩm

### 1.1. Bốn "bẫy tài chính" thường gặp khiến trợ lý AI trả lời sai âm thầm
Khác với hỏi đáp văn bản thông thường, một câu hỏi tài chính bằng tiếng Việt rất ngắn gọn nhưng ẩn chứa nhiều quy ước ngầm. Nếu AI chỉ tìm số rồi tính nhanh, người dùng rất dễ nhận phải một con số sai mà không nhận ra:

1. **Bẫy đơn vị (`%` tương đối vs điểm phần trăm):**
   - Khi hỏi *"Biên lợi nhuận năm 2024 tăng bao nhiêu so với năm 2023?"* (ví dụ biên lợi nhuận tăng từ `10%` lên `12%`, hoặc từ `20%` lên `25%` ở công ty giả lập `SYN_B`):
     - Nếu hiểu theo **chênh lệch tuyệt đối (điểm phần trăm)**: `25% - 20% = 5 điểm phần trăm` (tức `0,05` theo thang thập phân).
     - Nếu hiểu theo **tốc độ tăng tương đối**: `(25% - 20%) / 20% = +25%`.
   - Cả hai phép tính đều đúng về mặt số học, nhưng trả sai cách hiểu là sai bản chất tài chính.
2. **Bẫy kỳ báo cáo (Quý đơn lẻ vs Lũy kế từ đầu năm):**
   - Trong báo cáo quý Việt Nam thường có đồng thời số phát sinh trong quý và số lũy kế từ đầu năm. Trên dữ liệu giả lập `SYN_A` có doanh thu Q1 = `100` tỷ, Q2 = `120` tỷ, Q3 = `180` tỷ:
     - Hỏi *"Doanh thu riêng Q3/2024"* → đáp số phải là **`180` tỷ**.
     - Hỏi *"Doanh thu lũy kế 9 tháng 2024"* → đáp số phải là **`400` tỷ** (`100 + 120 + 180`).
   - AI rất hay đọc nhầm dòng lũy kế thay cho số riêng quý 3 (hoặc ngược lại).
3. **Bẫy đặc thù kế toán Việt Nam (Ngân hàng, Phạm vi cổ đông & Ca số liệu khó):**
   - **Ngân hàng không có "Doanh thu thuần":** Nếu người dùng hỏi *"Doanh thu thuần 2024 của ngân hàng SYN_BANK là bao nhiêu?"*, một hệ thống cẩn trọng không được tự ý lấy *Thu nhập lãi thuần* (`30` tỷ) hay *Tổng thu nhập hoạt động* (`40` tỷ) để trả lời thay, mà phải **hỏi làm rõ** người dùng muốn xem chỉ tiêu nào.
   - **Phân tách cổ đông mẹ vs toàn tập đoàn & điều kiện xác định:** Khi tính ROE, phải tách riêng lợi nhuận/vốn chủ của *cổ đông công ty mẹ* với *toàn tập đoàn* (gồm lợi ích cổ đông không kiểm soát); nếu vốn chủ sở hữu `≤ 0` hoặc thiếu vốn đầu kỳ (như ca giả lập `SYN_E`), phép tính không xác định hoặc thiếu dữ liệu — tuyệt đối không tự lấy vốn cuối kỳ thay thế. Tương tự, tăng trưởng trên mẫu số bằng `0` (`SYN_F`) phải báo *"không có ý nghĩa"*, không báo lỗi chia cho 0 hay bịa con số.
4. **Bẫy phiên bản báo cáo tài chính:**
   - Doanh nghiệp thường công bố báo cáo quý ban đầu, sau đó báo cáo năm/kiểm toán hoặc cột so sánh năm sau có thể điều chỉnh lại số năm trước. Cùng một công thức trừ đúng, chạy trên hai phiên bản báo cáo khác nhau sẽ cho hai kết quả khác nhau — do đó hệ thống bắt buộc phải lưu vết ngày công bố và phiên bản báo cáo đã dùng.

### 1.2. Đặt cạnh các sản phẩm hiện có trên thị trường

| Hệ thống đối chiếu | Người dùng hiện làm được gì? | Phần đóng góp riêng của đề tài nhóm |
|---|---|---|
| **FiinTrade (Việt Nam)** | Xem bảng chỉ số tài chính doanh nghiệp, so sánh doanh nghiệp với ngành để hỗ trợ phân tích. | Nhóm khảo sát sâu bước chuyển từ **câu hỏi tiếng Việt tự nhiên sang phép tính cụ thể**: hệ thống có hiểu đúng kỳ, phạm vi cổ đông, đơn vị hay biết hỏi lại khi mơ hồ? |
| **AlphaSense (Generative Search)** | Hỏi trên kho tài liệu nghiên cứu, đọc câu trả lời tổng hợp và mở trích dẫn về trang tài liệu nguồn để kiểm chứng. | Đối với câu hỏi cần tính ra con số chính xác, nhóm nối thêm khâu đối chiếu **từng ô số đầu vào, công thức tính, nhãn kỳ và đáp án chuẩn**. Việc mở đúng tài liệu mới chỉ là bước đầu của chuỗi kiểm chứng. |
| **Nguyên mẫu của nhóm** | Đưa cùng một câu hỏi qua **4 kiến trúc khác nhau**, lưu đầu ra chuẩn hóa và chấm theo cùng quy ước. | Có thể cô lập từng khâu (hiểu câu hỏi vs lấy dữ liệu vs thực thi phép tính) để đo tác động trực tiếp lên tỷ lệ **sai âm thầm**, **từ chối đúng**, **hỏi lại** và **lỗi thực thi**. |

> **Lưu ý trung thực:** Đối chiếu trên dựa vào tài liệu mô tả chức năng công khai của hai sản phẩm; nhóm chưa chạy bộ 42 câu Test lên FiinTrade hay AlphaSense nên không đưa ra bảng xếp hạng độ chính xác giữa các sản phẩm thương mại.

---

## 2. Kiến trúc tổng thể hệ thống & Thiết kế 4 phương pháp đối chứng

Để trả lời câu hỏi nghiên cứu một cách khách quan, nhóm thiết kế kiến trúc **5 tầng tách biệt**, trong đó 4 phương pháp (`B0`, `A`, `B`, `C`) đều sử dụng chung dữ liệu đầu vào cố định và xuất ra cùng một cấu trúc kết quả chuẩn hóa để bộ chấm đánh giá công bằng:

```mermaid
flowchart TD
    Q["Câu hỏi tiếng Việt + Ngày hỏi"] --> M0["Nhánh B0: Bộ quy tắc nhận diện"]
    Q --> MA["Nhánh A: LLM tự viết mã Pandas"]
    Q --> MB["Nhánh B: LLM viết mã gọi hàm chỉ tiêu"]
    Q --> MC["Nhánh C: LLM điền truy vấn JSON giới hạn"]

    MA --> SB["Môi trường thực thi cô lập Sandbox"]
    MB --> SB

    M0 --> SL["Lớp ngữ nghĩa tài chính (16 chỉ số chuẩn)"]
    MC --> SL
    SB -->|"Nhánh B gọi hàm chuẩn"| SL

    SB -->|"Nhánh A đọc trực tiếp"| DW["Kho Snapshot v1.0: Bảng rộng 858 dòng"]
    SL --> DL["Kho Snapshot v1.0: Bảng dài 9.582 dòng"]

    M0 --> OC["Cấu trúc đầu ra thống nhất (6 trạng thái + Công thức + Cảnh báo + Truy vết)"]
    SB --> OC
    MC --> OC

    OC --> EV["GĐ3: Bộ chấm 4 đại lượng & Bootstrap 2.000 lần"]
    OC --> UI["GĐ4: Giao diện Demo truy vết về ô số gốc"]
```

### 2.1. Vai trò của 4 phương pháp & 3 cặp đối chứng khoa học

| Phương pháp | Cách hoạt động cốt lõi | Mục tiêu quan sát khoa học |
|---|---|---|
| **B0 — Hệ quy tắc nền (Baseline)** | Dùng bộ phân tích ngữ pháp tiếng Việt viết sẵn để nhận diện ý định câu hỏi rồi gọi thẳng Bộ thực thi chuẩn. | Đo độ bao phủ tối đa khi việc hiểu câu phụ thuộc hoàn toàn vào các mẫu quy tắc cố định do con người lập trình. |
| **A — Mô hình ngôn ngữ viết mã trên bảng** | LLM (`qwen2.5:3b`) nhận mô tả bảng dữ liệu rộng cùng công thức bằng văn bản, tự viết mã Python/Pandas chạy trong Sandbox để lọc, ghép và tính. | Khảo sát khả năng AI **tự ghép phép tính phức tạp**, đồng thời quan sát rủi ro chọn sai dòng, sai kỳ hoặc tính sai âm thầm. |
| **B — Mô hình ngôn ngữ gọi hàm tài chính** | LLM viết mã Python trong Sandbox nhưng các phép tính chỉ số cốt lõi được gọi qua **thư viện hàm của Lớp ngữ nghĩa chuẩn hóa**. | Khi công thức tài chính cơ bản đã được chuẩn hóa sẵn, quan sát xem AI còn vướng ở tên hàm, tham số kỳ hay bước ghép kết quả nhiều lớp nào. |
| **C — Truy vấn JSON có cấu trúc giới hạn** | LLM không viết mã tự do mà chỉ điền thông tin câu hỏi vào **khuôn JSON cố định** (tra cứu / xếp hạng / lọc / làm rõ / báo ngoài phạm vi) để đưa vào Bộ thực thi dùng chung với B0. | Kiểm chứng tác động của việc **giới hạn ngôn ngữ truy vấn**: giảm được bao nhiêu lỗi chạy/sai âm thầm, nhưng khiến những câu ghép nào vượt ngoài khả năng biểu đạt? |

**Ba cặp so sánh định hướng cách đọc kết quả:**
- **B0 vs C:** Dùng chung Bộ thực thi và Lớp ngữ nghĩa → cô lập hoàn toàn sự khác biệt ở **khâu hiểu câu hỏi** (quy tắc cố định vs LLM chọn cấu trúc).
- **A vs B:** Cùng cho LLM viết mã Python trong Sandbox → đo tác dụng của **Lớp ngữ nghĩa tài chính** so với để mô hình tự lập trình trên bảng số thô.
- **B vs C:** Cùng tựa trên Lớp ngữ nghĩa → đo sự đánh đổi giữa **linh hoạt viết mã** và **siết chặt bằng truy vấn JSON giới hạn**.

### 2.2. Cấu trúc đầu ra thống nhất (6 trạng thái hành vi & chống cảnh báo chung chung)
Mọi phương pháp đều phải trả về một đầu ra theo **Hợp đồng đầu ra chung (Output Contract)** gồm con số/bảng, nhãn kỳ chuẩn hóa, đơn vị (`VND`, tỷ lệ thập phân `ratio`, điểm phần trăm `pp`, số lần `times`), công thức đã dùng, tọa độ ô nguồn gốc và **đúng 1 trong 6 trạng thái**:

1. **`ok` (Trả lời hợp lệ):** Có giá trị số hữu hạn (dạng đơn hoặc bảng nhiều mã), kèm kỳ và công thức rõ ràng.
2. **`empty_valid` (Lọc rỗng hợp lệ):** Phép lọc chạy trên dữ liệu đầy đủ và xác nhận không có doanh nghiệp nào thỏa điều kiện (`0` dòng).
3. **`missing_data` (Thiếu dữ liệu):** Thiếu ô số đầu vào hoặc báo cáo kỳ đó chưa công bố tại ngày hỏi (không tính là trả lời được).
4. **`not_meaningful` (Không có ý nghĩa tài chính):** Phép tính rơi vào trường hợp không xác định như mẫu số ≤ 0, mẫu số gần 0, hoặc vốn chủ sở hữu âm.
5. **`needs_clarification` (Cần hỏi làm rõ):** Câu hỏi mơ hồ kỳ/đơn vị/chỉ tiêu ngân hàng/phạm vi cổ đông — hệ thống phải dừng lại và đưa ra danh sách lựa chọn cụ thể.
6. **`not_applicable` (Ngoài phạm vi):** Mã cổ phiếu ngoài VN30 được chọn, chỉ tiêu không áp dụng cho loại hình doanh nghiệp, hoặc phép tính nằm ngoài ngôn ngữ truy vấn của hệ thống.

> **Nguyên tắc chống "cảnh báo cho có":** Hệ thống chấm điểm chỉ công nhận cảnh báo khi cảnh báo đó chỉ rõ **đối tượng gặp vấn đề** (mã cổ phiếu nào, kỳ nào hoặc khoản mục kế toán nào bị thiếu/âm), loại bỏ hoàn toàn các câu cảnh báo chung chung kiểu *"dữ liệu có thể chưa đầy đủ"*.

---

## 3. Ví dụ minh họa đầu-cuối (trên dữ liệu giả lập công khai)

Các ví dụ dưới đây được lấy nguyên từ **bộ ví dụ giả lập công khai (tập Dev)** của nhóm, tuyệt đối không sử dụng bất kỳ câu hỏi hay số liệu thật nào trong tập Test niêm phong.

### Ví dụ 1: Cùng 1 câu hỏi tính toán đi qua cả 4 phương pháp (`SYN_B`)
- **Bối cảnh giả lập (`SYN_B`):** Biên lợi nhuận năm 2023 là `20%` (`0,20`), năm 2024 là `25%` (`0,25`).
- **Câu hỏi:** *"Biên lợi nhuận năm 2024 của SYN_B tăng bao nhiêu điểm phần trăm so với 2023?"*

| Phương pháp | Diễn biến bên trong hệ thống | Đầu ra chuẩn hóa gửi về người dùng & bộ chấm |
|---|---|---|
| **B0 (Quy tắc)** | Bộ quy tắc nhận diện mã `SYN_B`, chỉ số biên lợi nhuận ròng, kỳ `2024`, phép so sánh cùng kỳ theo **điểm phần trăm** → gọi hàm Lớp ngữ nghĩa tính `0,25 - 0,20`. | **Trạng thái:** `ok` · **Giá trị:** `0,05` · **Đơn vị:** `pp` (`5` điểm %) · **Kỳ:** `FY2024` · **Công thức:** Biên LN năm 2024 trừ Biên LN năm 2023. |
| **A (LLM + Pandas)** | LLM đọc mô tả bảng rộng, sinh đoạn mã Python lọc 2 dòng năm 2023 và 2024 của `SYN_B`, tự viết công thức `npat/net_revenue` ở 2 năm rồi lấy hiệu `m24 - m23`, chạy trong Sandbox. | **Trạng thái:** `ok` · **Giá trị:** `0,05` (nếu model hiểu đúng điểm `%`) · **Rủi ro thực tế trên câu phức tạp:** model dễ lấy nhầm cột quý 4 thay vì cả năm, hoặc tính nhầm `(0,25 - 0,20) / 0,20 = 25%` rồi gắn nhầm đơn vị. |
| **B (LLM + Hàm chuẩn)** | LLM sinh đoạn mã Python gọn gọi thẳng hàm của Lớp ngữ nghĩa với chỉ số `gross_margin` / `net_margin`, kỳ `2024Q4`, tham số biến đổi theo năm + điểm phần trăm. | **Trạng thái:** `ok` · **Giá trị:** `0,05` · **Đơn vị:** `pp` · **Điểm thuận lợi:** không phải tự viết công thức chia doanh thu, giảm rủi ro sai số học cơ bản. |
| **C (LLM + JSON)** | LLM không viết mã mà điền vào khuôn JSON: `{hành động: tra cứu, mã: SYN_B, chỉ tiêu: biên lợi nhuận, kỳ: 2024, phép biến đổi: chênh lệch điểm % năm}` → Bộ thực thi chạy y hệt B0. | **Trạng thái:** `ok` · **Giá trị:** `0,05` · **Đơn vị:** `pp` · **Điểm mạnh:** không bao giờ gặp lỗi cú pháp Python; nếu gặp phép ghép vượt ngoài 16 chỉ số thì trả rõ trạng thái *ngoài ngôn ngữ* thay vì đoán bừa. |

### Ví dụ 2: Hành vi đúng chuẩn với câu hỏi đặc thù ngân hàng (`SYN_BANK`)
- **Bối cảnh giả lập (`SYN_BANK`):** Ngân hàng giả lập có *Thu nhập lãi thuần (NII)* = `30` tỷ VND, *Tổng thu nhập hoạt động (TOI)* = `40` tỷ VND, không có khoản mục "Doanh thu thuần".
- **Câu hỏi:** *"Doanh thu thuần 2024 của SYN_BANK là bao nhiêu?"*
- **Cách trả lời sai âm thầm (không đạt):** AI tự lấy NII = `30` tỷ hoặc TOI = `40` tỷ trả lời thẳng như thể đó là doanh thu thuần.
- **Cách hệ thống của nhóm xử lý đúng chuẩn:**
  - **Trạng thái:** `needs_clarification` (Cần làm rõ), không xuất giá trị số (`value = null`).
  - **Danh sách gợi ý trả lại cho người dùng:** `["net_interest_income" (Thu nhập lãi thuần), "total_operating_income" (Tổng thu nhập hoạt động)]`.
  - **Cảnh báo định vị cụ thể:** Mã `bank_no_net_revenue`, gắn rõ `SYN_BANK` và kỳ `FY2024` — giải thích ngân hàng không báo cáo doanh thu thuần như doanh nghiệp phi tài chính.

### Ví dụ 3: Phân biệt "Không có ý nghĩa" vs "Thiếu dữ liệu" (`SYN_F` & `SYN_E`)
- **Ca `SYN_F` (Mẫu số tăng trưởng bằng 0):** Doanh thu 2023 = `0` VND, năm 2024 = `100` tỷ VND. Khi hỏi *"Doanh thu SYN_F năm 2024 tăng YoY bao nhiêu?"*, hệ thống trả trạng thái **`not_meaningful`** kèm cảnh báo `non_positive_base` chỉ rõ ô `Doanh thu thuần` của `SYN_F` kỳ `2023` bằng 0.
- **Ca `SYN_E` (Thiếu vốn chủ đầu kỳ khi tính ROE TTM):** Lợi nhuận 4 quý đều có, vốn cuối kỳ 2024 = `100` tỷ VND, nhưng vốn đầu kỳ (cuối 2023) bị trống (`null`). Hệ thống trả trạng thái **`missing_data`** kèm cảnh báo `missing_input` chỉ rõ thiếu `Vốn chủ sở hữu cổ đông mẹ` của `SYN_E` kỳ `2023Q4` — giữ đúng nguyên tắc kế toán *không tự ý lấy vốn cuối kỳ thay thế*.

---

## 4. Các hạng mục nhóm ĐÃ HOÀN THÀNH qua 3 giai đoạn (GĐ1 → GĐ3)

### 4.1. Tổng quan tiến độ theo lộ trình dự án

| Giai đoạn | Mục tiêu chính | Thành quả đã đạt được & bàn giao | Trạng thái |
|---|---|---|---|
| **GĐ1 — Khởi tạo & Pilot** | Chốt quy ước dữ liệu, xây Bộ chấm và thử nghiệm trên `5` mã, `30` câu Pilot | Chốt quy ước số liệu khó & thời gian; hoàn tất Bộ chấm `4` đại lượng và vượt qua buổi *"Tấn công bộ chấm"* với các ca giả lập sai kỳ, hoán đổi mã, cảnh báo chung chung, hỏi lại thừa. | **Hoàn thành** |
| **GĐ2 — Dữ liệu VN30 & Khóa Benchmark** | Thu thập toàn bộ VN30, xây A/B & niêm phong tập Test | Khóa **Snapshot v1.0** (`26` mã, `9.582` dòng); hoàn thành kiểm toán `100` mẫu phân tầng đối chiếu PDF; tách xong `38` câu Dev và niêm phong **`42` câu Test** (`κ = 0,8843`); hoàn thiện Sandbox an toàn (`12/12` ca đạt). | **Hoàn thành (đạt cổng GĐ2 có ghi giới hạn)** |
| **GĐ3 — Chạy Test mù & Chấm điểm** | Tối ưu trên Dev, dựng hệ thống C, chạy Test mù nhiều seed và chẩn đoán lỗi | Hoàn thành Phương pháp C; chạy đủ **`798` lượt Test mù**; thống nhất 4 bên quy ước chấm **`v1.2`**; chạy Bootstrap **`2.000` lần** theo `9` họ câu; rà độc lập **`16` ca chẩn đoán**; mở niêm phong bảng điểm nội bộ ngày `15/12/2026`. | **Xong phần kỹ thuật (chờ ký biên bản cổng GĐ3)** |
| **GĐ4 — Phân tích lỗi sâu & Demo truy vết** | Giải trình từng cơ chế lỗi, hoàn thiện Demo truy vết về ô số gốc & tái lập độc lập | Đã chốt phân công trọng tâm cho 5 thành viên và chuẩn bị báo cáo tiến độ/slide trình giảng viên. | **Đang chuyển giao** |

### 4.2. Bốn trụ cột kỹ thuật đã nghiệm thu tính đến hiện tại
1. **Kho dữ liệu Snapshot v1.0 & Kiểm toán chất lượng nguồn:**
   - Rà soát danh mục VN30, chốt **`26` mã đủ điều kiện** (`15` doanh nghiệp phi tài chính + `11` ngân hàng; loại nhóm chứng khoán/bảo hiểm do khác cấu trúc BCTC), phủ giai đoạn `2020Q1–2026Q3` (và các kỳ năm `FY2020–FY2025`), lưu song song bảng dài (`9.582` dòng) và bảng rộng (`858` dòng) kèm mốc ngày công bố và tham chiếu nguồn.
   - Kiểm toán **`100` mẫu phân tầng** đối chiếu báo cáo PDF gốc: **`95/100` khớp bản gốc ban đầu**; **`5` ngoại lệ** đều được lập phiếu giải trình minh bạch (1 ca chênh `1` VND làm tròn trên nguồn thứ cấp, 1 ca cần chọn kỳ bán niên soát xét có trước ngày hỏi, 2 ca khác phiên bản công bố sau ngày hỏi, và 1 ca số liệu nguồn thứ cấp chưa có PDF gốc từ nhà phát hành). Nhóm quyết định giữ nguyên Snapshot v1.0 và công khai 5 giới hạn này.
2. **Hệ thống xử lý B0, A, B, C & Môi trường chạy cô lập (Sandbox):**
   - Cả 4 phương pháp đều tích hợp chung giao thức chạy theo lịch trình, cố định tham số mô hình (`qwen2.5:3b`, `temperature = 0`, ngữ cảnh `8192` token, tối đa `1024` token đầu ra, tối đa `3` lượt gọi khi tự sửa) và đảm bảo bộ chạy **tuyệt đối không đọc được đáp án Gold**.
   - Sandbox ngăn chặn mã AI sinh ra truy cập mạng, đọc ghi tệp ngoài vùng cấp phép hoặc chạy quá giới hạn CPU/thời gian (`12/12` ca kiểm thử an toàn và chống lỗi hồi quy đều đạt).
3. **Quy trình phân tách vai trò 5 thành viên & Kiểm chứng chéo đa bên:**
   - Giữ chặt nguyên tắc độc lập khoa học: người phát triển mô hình (Cúc, Lanh) chỉ làm việc trên `38` câu Dev; người giữ Test & tính Gold độc lập (Hiền) tách khỏi người xây dựng lớp tính toán; người kiểm toán & vận hành bộ chấm (Linh) giữ Gold niêm phong và chỉ chấm dựa trên log thô thu được.
   - Khi rà soát đợt chạy đầu tiên phát hiện độ lệch quy ước chuyển đổi giữa Gold và hợp đồng đầu ra (như quy đổi thang điểm phần trăm `×100` sang thang phân số, cách xử lý 9 họ câu ghép ngoài danh mục và ứng viên làm rõ phạm vi ROE), cả 4 thành viên chuyên môn liên quan đã kiểm chứng trên ví dụ giả lập và ký duyệt quy ước chấm **`v1.2`** trước khi công bố bảng điểm chính thức — vẫn giữ nguyên hoàn toàn log gốc và không chạy lại mô hình.
4. **Hoàn tất phiên Test mù `798` lượt & Tái lập độc lập:**
   - Phiên chạy gồm `42` câu Test × (`1` lượt B0 + `3` phương pháp LLM A/B/C × `3` seed `11, 22, 33` × `2` chế độ *lần đầu* và *được sửa*) = **`798` lượt** (`426` lượt có lỗi thực thi ở bước thu log, `372` lượt xuất được đầu ra).
   - Bảng điểm `v1.2` và Bootstrap `2.000` lần do người chấm bàn giao đã được người giữ Test **tái chạy và đối chiếu khớp hoàn toàn** mã kiểm chứng toàn vẹn tệp.

---

## 5. Kết quả thực nghiệm GĐ3, Chẩn đoán lỗi & Giới hạn công bố

### 5.1. Bảng kết quả chính thức trên `42` câu Test ghép (`Scorer v1.2`)

*(Số liệu của A, B, C là trung bình qua 3 seed `11, 22, 33`. "Sai âm thầm" là tỷ lệ lượt hệ thống trả ra được đáp án `ok` hoặc `empty_valid` nhưng bộ chấm kết luận sai, tính trên tổng số câu `N`.)*

| Cách chạy | Tỷ lệ trả lời (`A/N`) | Sai trong số đã trả lời (`W/A`) | Đúng trên toàn bộ câu | Sai âm thầm trên toàn bộ câu |
|---|---:|---:|---:|---:|
| **B0 · lần đầu** | `14,3%` | `100%` | **`0%`** | `14,3%` |
| **A · lần đầu** | `23,8%` | `100%` | **`0%`** | `23,8%` |
| **A · được sửa** | `95,2%` | `100%` | **`0%`** | **`95,2%`** |
| **B · lần đầu** | `0%` | `N/A` *(mẫu số = 0)* | **`0%`** | `0%` |
| **B · được sửa** | `2,4%` | `100%` | **`0%`** | `2,4%` |
| **C · lần đầu** | `14,3%` | `100%` | **`0%`** | `14,3%` |
| **C · được sửa** | `14,3%` | `100%` | **`0%`** | `14,3%` |

### 5.2. Phân tích 4 cơ chế thất bại cốt lõi rút ra từ dữ liệu
1. **Nhánh A — "Sửa được lỗi chạy làm bùng nổ Sai âm thầm":**
   - Ở lượt đầu, A chỉ qua được bước thực thi ở trung bình `10/42` câu (`23,8%`). Khi bật vòng tự sửa (tối đa 3 lượt gọi chỉ nhận thông báo lỗi kỹ thuật Python như lỗi chỉ mục hay tên biến), A sửa thành công mã chạy tới **`40/42` câu mỗi seed (`95,2%`)**.
   - Tuy nhiên, **cả `40/42` câu đó đều sai tiêu chí đầy đủ của Gold** (sai số liệu, sai kỳ, hoặc thiếu/sai trường bắt buộc). Điều này chứng minh vòng tự sửa chỉ vá được *lỗi lập trình*, hoàn toàn không sửa được *sai lầm tài chính*, dẫn đến đánh lừa người dùng bằng con số có vẻ hợp lệ.
2. **Nhánh C — "Biết dừng lại khi vượt quá ngôn ngữ nhưng còn thiếu ngữ cảnh hỏi lại":**
   - Ở lượt đầu, `108/126` lượt của C bị lỗi ngôn ngữ truy vấn (mặc dù 100% vẫn sinh ra cấu trúc JSON đọc được, không lỗi cú pháp JSON).
   - Ở chế độ tự sửa, **`126/126` lượt sạch mã lỗi thực thi**, nhưng kết quả không tăng tỷ lệ trả lời mà giữ ở **`14,3%` (`18/126` lượt biểu đạt thành công)**, còn **`108/126` lượt** mô hình tự nhận biết câu hỏi vượt quá khả năng biểu đạt (`unsupported`). Cơ chế này giúp C tránh được bùng nổ sai âm thầm như A (`14,3%` so với `95,2%`), song vẫn chưa đạt mục tiêu trả lời đúng câu ghép.
3. **Nhánh B — "Nghẽn ở giao diện gọi thư viện chỉ tiêu":**
   - Mô hình nhỏ `qwen2.5:3b` gặp khó khăn lớn khi vừa phải nhớ đúng tên hàm và quy ước định dạng kỳ/biến đổi của Lớp ngữ nghĩa, vừa phải tự viết logic ghép nhiều chỉ tiêu bằng Python, dẫn đến tỷ lệ trả lời `0%` (lần đầu) và chỉ `2,4%` (sau sửa).
4. **Kết quả rà độc lập `16` ca lỗi mẫu (Chẩn đoán sâu Mục 6.5):**
   - **Tác động của phiên bản báo cáo nguồn (`14` ca số học):** Khi Hiền và Linh lấy công thức tính lại trực tiếp từ **các ô nguồn đã niêm phong**, kết quả khớp Gold **`14/14` ca**. Nhưng khi chạy đúng công thức đó trên **Snapshot v1.0**, chỉ **`6/14` ca khớp**, **`7/14` ca lệch ngoài dung sai** và **`1/14` ca thiếu ô**. Nguyên nhân nằm ở sự khác biệt phiên bản giữa báo cáo quý công bố ban đầu và số liệu kiểm toán / cột so sánh trình bày lại ở năm sau.
   - **Giới hạn biểu đạt câu ghép (`14` ca số học qua C):** Khi chuyển truy vấn chuẩn của `14` ca số học vào bộ thực thi của C, **`14/14` ca đều nằm ngoài danh mục biểu đạt** của bản khóa hiện tại.
   - **Đánh mất ngữ cảnh khi hỏi lại (`2` ca hỏi phạm vi ROE):** Ở 2 ca yêu cầu người dùng chọn giữa ROE cổ đông mẹ và ROE toàn tập đoàn, C đưa đúng 2 lựa chọn nhưng đầu ra lại thiếu mất **mã doanh nghiệp** và **kỳ báo cáo** theo Gold nên vẫn bị bộ chấm đánh sai.

### 5.3. Các giới hạn được nhóm công khai minh bạch
- **Độ trung thực diễn giải (`faithfulness`) = `N/A`:** Chưa chạy phép thử hoán đổi giá trị giữa hai thực thể; nhóm đã thống nhất ghi nhận giới hạn này tại cổng GĐ3.
- **Độ đúng trên cặp đối lập = `N/A`:** Tập Test niêm phong không đăng ký cặp đối lập (nhóm đã chấm `5` cặp nhất quán kế toán có sẵn).
- **Cắt 2 thí nghiệm phụ (`B1` và `D`):** Thực hiện đúng quy tắc ưu tiên cắt giảm khi siết tiến độ để tập trung hoàn tất chấm điểm, Bootstrap và chẩn đoán 4 hệ thống chính.
- **Phạm vi mẫu chẩn đoán `16` ca:** Chỉ dùng để xác định *cơ chế lỗi* chứ không dùng để suy rộng tỷ lệ phần trăm nguyên nhân cho toàn bộ `798` lượt chạy.
- **Kết quả `0%` gắn liền với điều kiện thí nghiệm đã khóa:** Áp dụng riêng cho bộ `42` câu ghép phức hợp, mô hình cục bộ kích thước nhỏ `qwen2.5:3b` và bản dựng đã khóa; hiện **chưa có cơ sở đưa nguyên mẫu này vào sử dụng thực tế** cho câu hỏi tài chính phức hợp.

---

## 6. Đối chiếu Mục tiêu (M1–M5), Kế hoạch GĐ4 & Câu hỏi xin ý kiến Giảng viên

### 6.1. Mức độ đáp ứng 5 Mục tiêu nghiệm thu của đề cương

| Mục tiêu | Yêu cầu cốt lõi trong kế hoạch | Tình trạng đến 15/12/2026 |
|---|---|---|
| **M1 (Dữ liệu)** | Kho VN30 ≥ 5 năm + kiểm toán ≥ 100 giá trị phân tầng | **Đạt (công khai 5 ngoại lệ):** Snapshot v1.0 (`26` mã, `9.582` dòng) + kiểm toán `100` mẫu (`95/100` khớp ban đầu, `5` phiếu giải trình). |
| **M2 (Chỉ số & Quy ước)** | 10–15 chỉ số chuẩn hóa kèm kiểm thử công thức, kỳ & ca "không xác định" | **Đạt:** `16` chỉ số chuẩn hóa, xử lý đầy đủ quý/lũy kế/TTM, ngân hàng, vốn âm, mẫu số ≤ 0. |
| **M3 (Benchmark)** | ≥ 100 câu, tách Test khóa, Gold độc lập, có `Cohen's κ` | **Đạt (`κ = 0,8843`):** `30` Pilot + `38` Dev + `42` Test (`110` câu), tách biệt người giữ Test và người làm mô hình. *(Ghi chú giới hạn: Test không có cặp đối lập).* |
| **M4 (Thực nghiệm & Thống kê)** | Bảng so sánh B0/A/B/C đủ 4 đại lượng, Bootstrap theo họ câu & phân tích lỗi | **Đã hoàn thành phần chấm & chẩn đoán GĐ3;** đang viết phân tích lỗi sâu theo từng cơ chế cho GĐ4 *(faithfulness = N/A)*. |
| **M5 (Demo truy vết & Tái lập)** | Demo hiển thị câu hiểu lại, kỳ, công thức, cảnh báo, truy vết ô gốc; tái lập độc lập kết quả | **Đang triển khai trọng tâm ở GĐ4** trên nền cấu trúc đầu ra và API truy vết đã có sẵn. |

### 6.2. Kế hoạch triển khai Giai đoạn 4 của 5 thành viên
1. **Chi (Dữ liệu & ETL):** Minh họa bằng một trường hợp cụ thể cách việc thay đổi phiên bản báo cáo (`report_version`) làm thay đổi kết quả tính toán dù công thức hoàn toàn giống nhau.
2. **Cúc (Lớp ngữ nghĩa & B0/C):** Giải thích rành mạch giới hạn biểu đạt của ngôn ngữ C bằng một ví dụ minh họa ngoài tập Test, nêu rõ những phép ghép nào chưa biểu đạt được.
3. **Lanh (A/B, Sandbox & Demo M5):**
   - Giải thích cơ chế kỹ thuật vì sao vòng tự sửa lỗi thực thi ở nhánh A lại làm tăng vọt tỷ lệ trả lời sai âm thầm (`23,8%` → `95,2%`) và phân tích khoảng trống giao diện ở nhánh B.
   - Xây dựng **Ứng dụng Demo truy vết (Mục tiêu M5)** với 5 thông tin minh bạch trên từng câu hỏi tiếng Việt: *(1)* Câu hiểu lại của hệ thống (kỳ, mã, chỉ số, phạm vi), *(2)* Con số kèm kỳ và phiên bản báo cáo, *(3)* Công thức áp dụng, *(4)* Cảnh báo định vị cụ thể kèm khuyến cáo miễn trừ trách nhiệm đầu tư, *(5)* Đường truy vết ngược về tận ô số trên báo cáo tài chính gốc; kèm kịch bản chạy tái lập toàn bộ kết quả.
4. **Hiền (Benchmark & Test Keeper):** Nối ví dụ minh họa với kỳ báo cáo, công thức chuẩn và tọa độ ô nguồn để người đọc/giảng viên tự kiểm chứng từng bước.
5. **Linh (Đánh giá & Kiểm toán):** Hoàn thiện bộ bảng số liệu công bố cuối cùng kèm định nghĩa mẫu số và các giới hạn; đồng bộ mã bộ chấm `v1.2` để nhóm tái chạy kiểm chứng độc lập trên Demo và kịch bản tái lập ở GĐ4.

### 6.3. Vấn đề nhóm xin ý kiến góp ý của Giảng viên
Để định hướng bước hoàn thiện ở GĐ4 và hướng phát triển tiếp theo, nhóm trân trọng xin ý kiến thầy về **hai lựa chọn ưu tiên**:
1. **Về hướng mở rộng kỹ thuật tiếp theo:** Dữ liệu thực nghiệm GĐ3 cho thấy cả *khả năng biểu đạt phép ghép của C* lẫn *sự đồng nhất phiên bản báo cáo nguồn* đều ảnh hưởng trực tiếp tới kết quả đúng/sai cuối cùng. Nhóm nên ưu tiên đầu tư trước vào **mở rộng phép ghép có kiểm soát** cho C để trả lời được câu phức hợp, hay ưu tiên **đồng nhất phiên bản nguồn** (báo cáo quý gốc vs kiểm toán trình bày lại) trước khi mở rộng ngôn ngữ? *(Nhóm dự kiến nếu làm thí nghiệm tiếp nối sẽ chỉ thay đổi từng yếu tố một trên một tập câu giữ riêng mới.)*
2. **Về phạm vi nghiệm thu GĐ4:** Với các giới hạn đã báo cáo trung thực (`faithfulness = N/A`, cặp đối lập Test = `N/A`, kết quả `0%` trên 42 câu ghép với mô hình 3B), thầy có yêu cầu bổ sung thêm thí nghiệm nhỏ nào trên ví dụ ngoài Test hay tập trung sâu vào giải trình cơ chế lỗi và hoàn thiện Demo truy vết M5?
