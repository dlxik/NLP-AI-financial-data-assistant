# Bộ Slide Báo Cáo Tiến Độ (15 Trang) — Trợ Lý Hỏi Đáp Dữ Liệu Tài Chính Tiếng Việt

> **Cách dùng:** Mỗi slide chỉ giữ chữ thật gọn để chiếu trên màn hình; phần giải thích thêm nằm ở mục **Gợi ý lời nói**. Toàn bộ ví dụ đều dùng số liệu giả lập công khai, không lộ dữ liệu Test.

---

## Slide 01 · Trợ lý AI Hỏi Đáp Dữ Liệu Tài Chính Tiếng Việt (VN30)

*Báo cáo Tiến độ Giai đoạn 1–3 • Ngày 15/12/2026*

- **Đề tài:** Đánh giá độ tin cậy của AI khi tính toán các câu hỏi tài chính tiếng Việt nhiều bước
- **Nhóm thực hiện:** 5 thành viên (Chi, Cúc, Lanh, Hiền, Linh)
- **Con số nổi bật:** **`26` mã VN30 · `4` kiến trúc đối chứng · `798` lượt chạy mù**

- **Gợi ý bố cục:** Trang bìa nền sáng, 3 thẻ số KPI lớn đặt ở chân trang (`26 mã VN30`, `4 nhánh xử lý`, `798 lượt thử nghiệm`).
- **Gợi ý lời nói:** *"Hôm nay nhóm em báo cáo tiến độ đến hết Giai đoạn 3: mục tiêu không chỉ là AI trả lời trôi chảy, mà là trả lời đúng phép tính tài chính Việt Nam và không sai âm thầm."*

---

## Slide 02 · Mở đầu: *"Từ 10% lên 12% là tăng bao nhiêu?"*

*Cùng một câu hỏi tiếng Việt — Hai đáp số đúng toán học nhưng khác bản chất*

| Cách hiểu | Phép tính | Đáp số | Ý nghĩa tài chính |
|---|---|---|---|
| **Hiểu 1: Mức chênh tuyệt đối** | `12% − 10%` | **`+2 điểm phần trăm`** | Tăng thêm 2 điểm `%` |
| **Hiểu 2: Tốc độ tăng tương đối** | `(12% − 10%) / 10%` | **`+20%`** | Tăng tương đối 20% so với nền cũ |

- **Thông điệp:** Một trợ lý đáng tin phải **nêu rõ cách hiểu / đơn vị** hoặc **chủ động hỏi lại**, không được chọn bừa 1 số.

- **Gợi ý bố cục:** Chia đôi màn hình thành 2 khối đối xứng (`+2 điểm %` bên trái, `+20%` bên phải) cùng một hộp câu hỏi chung ở trên; ghi chú nhỏ ở dưới: *Số liệu minh họa*.
- **Gợi ý lời nói:** *"Nếu người dùng hỏi ngắn gọn như vậy, cả +2 điểm % lẫn +20% đều đúng về toán học. Câu hỏi nghiên cứu của nhóm là: AI có nhận ra sự khác biệt này hay tự chọn một con số rồi trả lời như đúng rồi?"*

---

## Slide 03 · Bốn "bẫy tài chính" khiến AI dễ trả lời sai âm thầm

*Sai âm thầm = Con số nghe hợp lý, nhưng sai kỳ, sai đơn vị hoặc sai phạm vi mà không cảnh báo*

1. **Đơn vị `%` vs điểm phần trăm (`SYN_B`):** Biên lợi nhuận `20% → 25%` là `+5 điểm %` chứ không phải `+25%`.
2. **Quý đơn lẻ vs Lũy kế (`SYN_A`):** Q1=`100`, Q2=`120`, Q3=`180` tỷ → riêng Q3 là **`180` tỷ**, lũy kế 9 tháng là **`400` tỷ**.
3. **Đặc thù kế toán VN (`SYN_BANK`, `SYN_E`):** Ngân hàng không có *Doanh thu thuần*; ROE phải tách *cổ đông mẹ* vs *toàn tập đoàn* và dừng khi thiếu vốn đầu kỳ.
4. **Phiên bản báo cáo:** Số quý công bố ban đầu vs số kiểm toán trình bày lại ở năm sau cho kết quả khác nhau dù cùng công thức.

- **Gợi ý bố cục:** Lưới `2×2` gồm 4 thẻ vuông có biểu tượng + con số đậm ở mỗi thẻ (`20% → 25%`, `180 vs 400 tỷ`, `NII / TOI`, `Quý gốc vs Kiểm toán`).
- **Gợi ý lời nói:** *"Đây là 4 lỗi thực tế hay gặp nhất trên báo cáo tài chính Việt Nam: nhầm đơn vị, nhầm kỳ quý với lũy kế, đánh đồng chỉ tiêu ngân hàng với doanh nghiệp, và lệch phiên bản báo cáo."*

---

## Slide 04 · Đặt cạnh sản phẩm thị trường & Giá trị riêng của đề tài

*Không chỉ trích dẫn đúng tài liệu — Nhóm kiểm chứng đến từng phép tính*

| Hệ thống | Người dùng làm được gì? | Điểm mới của đề tài nhóm |
|---|---|---|
| **FiinTrade** | Tra bảng chỉ số & so sánh ngành | Khảo sát bước **chuyển từ câu hỏi tiếng Việt sang phép tính** |
| **AlphaSense** | Hỏi đáp & mở trang tài liệu trích dẫn | Kiểm chứng thêm **ô đầu vào, công thức, kỳ & đáp số chuẩn** |
| **Nguyên mẫu nhóm** | Chạy cùng câu hỏi qua **4 kiến trúc** | Đo chính xác **sai âm thầm, từ chối đúng, hỏi lại & lỗi chạy** |

*(Đối chiếu theo tài liệu chức năng công khai; nhóm chưa chạy bộ Test lên FiinTrade hoặc AlphaSense.)*

- **Gợi ý bố cục:** Bảng 3 dòng thoáng chữ; tô nhấn cột bên phải ("Điểm mới của đề tài nhóm").
- **Gợi ý lời nói:** *"Khác với các công cụ chỉ tra bảng có sẵn hoặc chỉ dẫn về trang PDF, nhóm kiểm soát toàn bộ chuỗi từ câu hỏi tiếng Việt đến phép tính cuối cùng và so sánh 4 kiến trúc song song."*

---

## Slide 05 · Kiến trúc tổng thể 5 tầng của hệ thống

*Cùng đầu vào dữ liệu — Khác nhau ở mức độ "tự do" của mô hình ngôn ngữ*

```mermaid
flowchart TD
    Q["Câu hỏi tiếng Việt + Ngày hỏi"] --> B0["B0: Bộ quy tắc viết sẵn"]
    Q --> A["A: LLM viết mã Pandas"]
    Q --> B["B: LLM viết mã gọi hàm chuẩn"]
    Q --> C["C: LLM điền truy vấn JSON"]

    A --> SB["Môi trường chạy cô lập Sandbox"]
    B --> SB
    SB --> DW["Snapshot v1.0: Bảng rộng 858 dòng"]

    B0 --> SL["Lớp ngữ nghĩa: 16 chỉ số chuẩn"]
    C --> SL
    SB --> SL
    SL --> DL["Snapshot v1.0: Bảng dài 9.582 dòng"]

    B0 --> OC["Đầu ra thống nhất: 6 trạng thái + Công thức + Truy vết"]
    SB --> OC
    C --> OC
```

- **Gợi ý bố cục:** Đặt sơ đồ làm trung tâm toàn slide; thêm nhãn ghi chú 6 trạng thái ở góc dưới (`ok`, `rỗng hợp lệ`, `thiếu dữ liệu`, `không ý nghĩa`, `cần làm rõ`, `ngoài phạm vi`).
- **Gợi ý lời nói:** *"Mọi phương pháp dùng chung kho Snapshot v1.0 và xuất ra cùng một cấu trúc kết quả gồm 6 trạng thái để bộ chấm so sánh hoàn toàn công bằng."*

---

## Slide 06 · Thiết kế đối chứng 4 phương pháp & 3 cặp so sánh

*Thay đổi từng biến số kiến trúc để biết lỗi phát sinh ở khâu nào*

| Nhánh | Cơ chế xử lý | Cặp so sánh | Điều đo được |
|---|---|---|---|
| **B0** | Quy tắc cố định → Bộ thực thi | **B0 vs C** | Khác biệt ở **khâu hiểu câu** (quy tắc vs LLM) |
| **A** | LLM tự viết mã Pandas trên bảng | **A vs B** | Tác dụng của **Lớp ngữ nghĩa chuẩn hóa** |
| **B** | LLM viết mã gọi thư viện chỉ tiêu | **B vs C** | Đánh đổi giữa **viết mã tự do vs JSON giới hạn** |
| **C** | LLM điền JSON → Bộ thực thi chuẩn | — | Dùng chung Bộ thực thi với B0 |

- **Gợi ý bố cục:** Bảng tóm tắt bên trái + 3 mũi tên đối chứng (`B0 ↔ C`, `A ↔ B`, `B ↔ C`) minh họa bên phải.
- **Gợi ý lời nói:** *"Nhóm thiết kế 3 cặp đối chứng: B0 với C tách riêng khâu hiểu câu; A với B đo vai trò chuẩn hóa công thức; còn B với C đo tác dụng của việc giới hạn ngôn ngữ truy vấn."*

---

## Slide 07 · Ví dụ minh họa 1: Cùng 1 câu hỏi qua 4 phương pháp (`SYN_B`)

*Câu hỏi giả lập: "Biên lợi nhuận năm 2024 tăng bao nhiêu điểm phần trăm so với 2023?" (`20% → 25%`)*

| Nhánh | Cách xử lý trên dữ liệu giả lập | Đáp số & Rủi ro quan sát |
|---|---|---|
| **B0 (Quy tắc)** | Khớp mẫu câu `điểm %` → gọi hàm tính hiệu năm | **`0,05` (`pp` = `5 điểm %`)**, kỳ `FY2024` |
| **A (LLM + Bảng)** | Tự viết công thức `LNST / Doanh thu` ở 2 năm rồi trừ | Đúng nếu chọn đúng dòng; **dễ nhầm kỳ quý hoặc ra `+25%`** |
| **B (LLM + Hàm)** | Gọi thẳng hàm biên lợi nhuận kèm biến đổi `điểm % năm` | **`0,05` (`pp`)**; giảm lỗi công thức nhưng dễ gọi sai tham số kỳ |
| **C (LLM + JSON)** | Điền JSON `{chỉ tiêu, kỳ 2024, phép chênh lệch điểm %}` | **`0,05` (`pp`)**; không lỗi cú pháp, câu quá phức tạp sẽ báo ngoài phạm vi |

- **Gợi ý bố cục:** Sơ đồ 4 luồng ngang xuất phát từ 1 ô câu hỏi ở bên trái, hội tụ về kết quả `0,05 pp` (`5 điểm %`) kèm thẻ cảnh báo rủi ro riêng của từng nhánh.
- **Gợi ý lời nói:** *"Trên câu giả lập đơn giản của SYN_B, cả 4 nhánh cùng hướng về 5 điểm %. Nhưng khi sang câu ghép phức tạp, nhánh A dễ tính nhầm dòng còn nhánh B dễ truyền sai tham số."*

---

## Slide 08 · Ví dụ minh họa 2: Khi nào hệ thống PHẢI dừng lại?

*Trả lời trung thực "thiếu / không xác định / cần làm rõ" quan trọng hơn đoán bừa 1 con số*

| Ca giả lập | Tình huống câu hỏi | Hành vi bắt buộc của hệ thống |
|---|---|---|
| **`SYN_BANK`** | Hỏi *"Doanh thu thuần 2024"* của ngân hàng (`NII=30` tỷ, `TOI=40` tỷ) | **`Cần làm rõ`:** Đưa 2 lựa chọn NII / TOI + cảnh báo ngân hàng không có doanh thu thuần |
| **`SYN_F`** | Hỏi tăng trưởng khi doanh thu năm gốc 2023 = `0` | **`Không có ý nghĩa`:** Chỉ rõ ô doanh thu 2023 bằng `0`, không xuất `%` |
| **`SYN_E`** | Hỏi ROE TTM 2024 nhưng thiếu vốn chủ đầu kỳ Q4/2023 | **`Thiếu dữ liệu`:** Báo thiếu ô vốn đầu kỳ, **không tự lấy vốn cuối kỳ thay thế** |

- **Gợi ý bố cục:** 3 thẻ dọc màu khác nhau (`Vàng = Hỏi lại`, `Cam = Không có ý nghĩa`, `Xám = Thiếu dữ liệu`) với 1 mũi tên gạch chéo các câu trả lời sai âm thầm.
- **Gợi ý lời nói:** *"Bộ chấm không chấp nhận cảnh báo chung chung. Hệ thống chỉ được công nhận hành vi đúng khi chỉ ra chính xác mã doanh nghiệp, kỳ báo cáo hoặc khoản mục nào đang gặp vấn đề."*

---

## Slide 09 · Thành quả đã hoàn thiện qua 3 giai đoạn (GĐ1 → GĐ3)

*Bốn trụ cột kỹ thuật đã khóa chuẩn bị cho GĐ4*

- **Dữ liệu (`Snapshot v1.0`):** `26` mã VN30 (`15` phi tài chính, `11` ngân hàng), `2020Q1–2026Q3`; `9.582` dòng dài & `858` dòng rộng; kiểm toán PDF **`95/100` khớp** (`5` ca có phiếu giải trình).
- **Lớp chỉ số & An toàn:** **`16` chỉ số chuẩn hóa** + môi trường Sandbox cô lập đạt **`12/12` ca kiểm thử bảo mật**.
- **Bộ Benchmark phân tách:** `30` Pilot + `38` Dev + **`42` Test (`9` họ ghép)**; kiểm định gán nhãn độc lập **`24/25` (`κ = 0,8843`)**.
- **Vận hành & Thống kê GĐ3:** Chạy xong **`798` lượt Test mù** (`qwen2.5:3b`); thống nhất 4 bên quy ước chấm **`v1.2`**; Bootstrap **`2.000` lần**.

- **Gợi ý bố cục:** Thanh tiến trình ngang 4 giai đoạn ở trên (`GĐ1 Đạt` → `GĐ2 Đạt` → `GĐ3 Xong kỹ thuật` → `GĐ4 Tiếp theo`) và 4 thẻ KPI lớn bên dưới.
- **Gợi ý lời nói:** *"Đến ngày 15/12, toàn bộ hạ tầng dữ liệu, bộ chỉ số, sandbox, benchmark 110 câu và 798 lượt chạy mù đã hoàn tất; bảng điểm v1.2 đã được tái lập độc lập khớp tuyệt đối."*

---

## Slide 10 · Cơ chế Test mù độc lập & Bộ 4 đại lượng đánh giá

*Tách 3 vai trò để đảm bảo mô hình không "học tủ" câu Test*

- **Tách vai trò:** Nhóm làm mô hình chỉ tối ưu trên `38` câu Dev · Người giữ Test giữ kín `42` câu · Người chấm chỉ chấm từ log thu được (kèm **tính toàn vẹn bằng mã băm**).
- **Quy mô chạy:** B0 (`1` lượt) + A, B, C (`3` seed `11, 22, 33` × `2` chế độ *lần đầu* / *được sửa*) = **`798` lượt** (`426` lỗi chạy · `372` có đầu ra).
- **4 đại lượng đo song song:**
  1. Tỷ lệ trả lời (`A/N`) &nbsp;|&nbsp; 2. Tỷ lệ sai trong câu đã trả lời (`W/A`)
  3. Độ đúng toàn tập (`(A−W)/N`) &nbsp;|&nbsp; 4. **Tỷ lệ Sai âm thầm** *(trả lời sai mà thiếu cảnh báo đúng)*

- **Gợi ý bố cục:** Sơ đồ 3 vai trò khép kín ở nửa trên (`Dev → Runner → Scorer`) và 4 hộp số đại lượng ở nửa dưới (nhấn mạnh hộp **Sai âm thầm**).
- **Gợi ý lời nói:** *"Nhờ tách riêng người giữ Test và dùng quy ước chấm v1.2 được cả 4 bên duyệt trước khi công bố trên log cũ, nhóm đảm bảo không chỉnh sửa mô hình theo đề Test."*

---

## Slide 11 · Kết quả chính thức trên 42 câu Test ghép (`Scorer v1.2`)

*Cả bốn phương pháp đều đạt `0%` đúng đầy đủ — Nhưng hành vi rất khác nhau*

| Cách chạy | Tỷ lệ trả lời | Sai trong số đã trả lời | Đúng toàn bộ | Sai âm thầm |
|---|---:|---:|---:|---:|
| **B0 · lần đầu** | `14,3%` | `100%` | **`0%`** | `14,3%` |
| **A · lần đầu** | `23,8%` | `100%` | **`0%`** | `23,8%` |
| **A · được sửa** | **`95,2%`** | `100%` | **`0%`** | **`95,2%`** |
| **B · lần đầu / sửa** | `0%` / `2,4%` | `N/A` / `100%` | **`0%`** | `0%` / `2,4%` |
| **C · lần đầu / sửa** | `14,3%` / `14,3%` | `100%` / `100%` | **`0%`** | `14,3%` / `14,3%` |

*(Số liệu A, B, C là trung bình 3 seed. Chưa có cơ sở đưa nguyên mẫu hiện tại vào dùng cho câu tài chính phức hợp.)*

- **Gợi ý bố cục:** Bảng gọn bên trái + biểu đồ cột ghép bên phải so sánh **Tỷ lệ trả lời** vs **Sai âm thầm** (nhấn màu đỏ vào cột `95,2%` của `A được sửa`).
- **Gợi ý lời nói:** *"Điểm quan trọng nhất trên bảng không chỉ là 0% đúng toàn bộ, mà là sự phân hóa hành vi giữa 4 phương pháp: đặc biệt là cột A sau khi tự sửa."*

---

## Slide 12 · Phát hiện 1: *"Sửa lỗi chạy"* lại phóng đại Sai âm thầm

*Tại sao tỷ lệ trả lời tăng vọt không đồng nghĩa với tăng độ đúng?*

| Khía cạnh so sánh | Nhánh A (Tự viết mã Pandas) | Nhánh C (Truy vấn JSON giới hạn) |
|---|---|---|
| **Ở lần gọi đầu** | `23,8%` trả lời (`10/42` câu) | `108/126` lượt báo lỗi ngôn ngữ (JSON vẫn hợp lệ) |
| **Sau vòng tự sửa** | Vọt lên **`95,2%` (`40/42` câu mỗi seed)** | **`126/126` lượt hết lỗi chạy** (`108` tự báo ngoài phạm vi) |
| **Hậu quả cuối cùng** | **Cả `40/42` câu đều sai → Sai âm thầm `95,2%`** | Không thổi phồng số sai → **Sai âm thầm giữ `14,3%`** |

- **Bài học:** Tự sửa chỉ vá được *lỗi lập trình Python*, không tự phát hiện được *sai lầm tài chính*.

- **Gợi ý bố cục:** Hai luồng mũi tên đối lập (`Nhánh A: Sửa lỗi kỹ thuật ➔ 95,2% Sai âm thầm` màu đỏ; `Nhánh C: Nhận diện vượt phạm vi ➔ Từ chối có cấu trúc` màu xanh dương).
- **Gợi ý lời nói:** *"Nếu chỉ nhìn tỷ lệ không lỗi, A được sửa trông rất ấn tượng với 95,2%. Nhưng thực chất AI chỉ chạy thông code rồi trả ra đáp số sai — ngược lại C nhận biết câu ngoài phạm vi và dừng lại."*

---

## Slide 13 · Phát hiện 2: Chẩn đoán độc lập 16 lượt lỗi mẫu (Mục 6.5)

*Ba cơ chế gốc giải thích vì sao hệ thống chưa trả lời đúng câu ghép*

1. **Lệch phiên bản báo cáo nguồn (`14` ca số học):**
   - Tính từ **ô nguồn niêm phong** khớp **`14/14`** · Dùng cùng công thức trên **Snapshot v1.0** chỉ khớp **`6/14`** (`7` lệch dung sai, `1` thiếu ô) do báo cáo quý gốc vs số kiểm toán trình bày lại.
2. **Trần biểu đạt của ngôn ngữ truy vấn C (`14/14` ca):**
   - Toàn bộ `14` truy vấn số học chuẩn đều rơi ngoài danh mục biểu đạt của bản khóa C.
3. **Mất ngữ cảnh khi hỏi làm rõ (`2` ca phạm vi ROE):**
   - C đưa đúng 2 lựa chọn cơ sở mẹ/tổng, nhưng **thiếu mã doanh nghiệp và kỳ** trong đầu ra nên vẫn bị chấm sai.

*(Mẫu `16` ca chỉ dùng để tìm cơ chế lỗi, không dùng ước lượng tỷ lệ cho toàn bộ `798` lượt.)*

- **Gợi ý bố cục:** 3 thẻ ngang đánh số `14/14 → 6/14`, `14/14 ngoài ngôn ngữ C`, và `2 ca thiếu mã/kỳ`.
- **Gợi ý lời nói:** *"Chẩn đoán độc lập cho thấy ngay cả khi công thức đúng 100%, việc khác phiên bản báo cáo cũng làm 7/14 ca lệch đáp số — đồng thời chỉ rõ 3 điểm kỹ thuật cần cải thiện tiếp."*

---

## Slide 14 · Tiến độ 5 Mục tiêu (`M1–M5`), Giới hạn & Demo truy vết GĐ4

*Bốn mục tiêu đã có kết quả định lượng — Trọng tâm tiếp theo là hoàn thiện Demo M5*

- **M1–M3 (Dữ liệu · 16 Chỉ số · Benchmark):** Đạt (`95/100` PDF khớp + `5` ngoại lệ; `κ = 0,8843`; `5` cặp nhất quán kế toán).
- **M4 (Đối chứng & Thống kê):** Đã chấm `798` lượt, Bootstrap `2.000` lần & rà `16` ca. *(Giới hạn công khai: `faithfulness = N/A`, cặp đối lập `N/A`, đã cắt `B1` & `D` theo ưu tiên).*
- **M5 (Giao diện Demo truy vết ở GĐ4):** Hiển thị đủ 5 thông tin cho từng câu hỏi tiếng Việt:
  1. Câu hiểu lại &nbsp;·&nbsp; 2. Số liệu kèm kỳ/phiên bản &nbsp;·&nbsp; 3. Công thức &nbsp;·&nbsp; 4. Cảnh báo & miễn trừ &nbsp;·&nbsp; **5. Truy vết về đúng ô PDF gốc**.

- **Gợi ý bố cục:** Cột trái là thanh checklist 5 mục tiêu (`M1–M5`); cột phải là khung wireframe minh họa 5 vùng thông tin của giao diện Demo truy vết M5.
- **Gợi ý lời nói:** *"Nhóm báo cáo trung thực các giới hạn chưa làm ở GĐ3 như phép thử hoán đổi thực thể (faithfulness = N/A) và tập trung toàn lực GĐ4 vào phân tích lỗi cùng giao diện Demo truy vết về tận ô số gốc."*

---

## Slide 15 · Phân công Giai đoạn 4 & Xin ý kiến Giảng viên

*Hoàn thiện giải trình cơ chế lỗi & Định hướng ưu tiên tiếp theo*

| Thành viên | Trọng tâm bàn giao Giai đoạn 4 |
|---|---|
| **Chi** (Dữ liệu) | Minh họa cụ thể 1 ca **đổi phiên bản báo cáo** làm thay đổi đáp số tính |
| **Cúc** (Ngữ nghĩa & C) | Giải thích **giới hạn biểu đạt của C** qua ví dụ minh họa ngoài Test |
| **Lanh** (A/B & Demo) | Giải trình cơ chế **sửa lỗi làm tăng sai âm thầm** ở A & dựng **Demo truy vết M5** |
| **Hiền** (Benchmark) | Nối câu minh họa với **kỳ, công thức và ô nguồn gốc** để người xem tự kiểm |
| **Linh** (Đánh giá) | Hoàn thiện **bảng số liệu công bố**, định nghĩa mẫu số & kiểm thử chéo Demo |

**Xin ý kiến Thầy:** Nên ưu tiên đầu tư trước vào **mở rộng phép ghép có kiểm soát cho C**, hay **đồng nhất phiên bản nguồn báo cáo** trước khi mở rộng ngôn ngữ?

- **Gợi ý bố cục:** Bảng phân công 5 dòng gọn ở nửa trên + hộp nổi bật màu xanh đậm ở dưới chứa câu hỏi xin ý kiến Giảng viên.
- **Gợi ý lời nói:** *"Đây là phân công hoàn thiện báo cáo Giai đoạn 4 của 5 thành viên. Nhóm em rất mong nhận được góp ý của thầy về thứ tự ưu tiên giữa mở rộng phép ghép của C và đồng nhất phiên bản nguồn trước ạ."*
