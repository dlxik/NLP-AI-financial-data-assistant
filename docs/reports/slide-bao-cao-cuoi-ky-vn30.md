# Nội dung Slide Báo cáo Cuối kỳ (13 Slides — Dễ hiểu, Tinh gọn cho 10 phút)

> **Cập nhật cách trình bày:** nội dung và số slide trong tệp này là bản gốc để đối chiếu. Khi dựng bản thuyết trình cuối, dùng [kịch bản 13 slide, 5 người nói liên tiếp](kich-ban-tung-slide-13-trang-5-nguoi-20261229.md): **Hiền → Chi → Cúc → Lanh → Linh**, tổng 9:30 gồm video 2:30. Bản đó có bảng đổi thứ tự, lời đọc và các câu cần sửa để khớp bằng chứng; thay các mốc thời gian cũ dưới đây.

> **Nguyên tắc thiết kế:** 13 slides (~45 giây/slide = **10 phút trình bày**), mỗi slide chỉ giữ **1 ý chính + 3–4 gạch đầu dòng ngắn**, lược bỏ các mã hash/commit/số liệu phụ để người nghe nắm trọn **(1) Vấn đề · (2) Kiến thức NLP & Vì sao · (3) Kết quả đạt được**.

---

## Slide 1 · Trang bìa *(0:30)*
**Trợ lý Hỏi Đáp Dữ liệu Tài chính Tiếng Việt trên BCTC Doanh nghiệp VN30**  
*Phòng chống "sai âm thầm" bằng phân rã kế hoạch nhiều bước, kiểm chứng nghiệp vụ và truy vết nguồn*

- **Đơn vị:** Viện Trí tuệ Nhân tạo — Trường ĐH Công nghệ — ĐHQGHN
- **Học phần:** Xử lý ngôn ngữ tự nhiên · Tháng 12/2026
- **Nhóm thực hiện:** Lê Hồng Phương Chi · Nguyễn Thị Thu Cúc · Nguyễn Thị Lan Anh · Nguyễn Thị Hiền · Linh

---

## Slide 2 · Vấn đề thực tế: Nỗi lo lớn nhất là "Sai âm thầm" *(0:45)*
**Khi hỏi AI về tài chính, trả lời trôi chảy là chưa đủ — điều nguy hiểm nhất là "Sai âm thầm".**

- **Sai âm thầm là gì?** AI trả ra một con số trông rất hợp lý, nhưng **sai kỳ, sai đơn vị hoặc sai công thức** mà không hề cảnh báo người dùng.
- **Ví dụ thực tế:** Hỏi *"Doanh thu thuần của một ngân hàng là bao nhiêu?"*
  - AI thông thường dễ tự lấy *Thu nhập lãi thuần* để trả lời thay → **Sai bản chất tài chính**.
  - Hệ thống chuẩn phải **dừng lại và hỏi làm rõ** người dùng muốn xem chỉ tiêu nào.
- **Mục tiêu của BTL:** Xây dựng trợ lý hỏi đáp tiếng Việt trên báo cáo VN30 có khả năng **tính toán nhiều bước, biết hỏi lại/từ chối khi mơ hồ và truy vết ngược về báo cáo gốc**.

---

## Slide 3 · 4 "bẫy" ngôn ngữ & tài chính Việt Nam *(0:45)*
**Vì sao câu hỏi tiếng Việt ngắn gọn lại dễ đánh lừa LLM?** *(Rút từ chuẩn mực kế toán VN & các công trình QA tài chính ACL/EMNLP)*

1. **Bẫy đơn vị (`%` vs điểm `%`):** Biên LN tăng từ 20% lên 25% là **+5 điểm %**, khác hẳn tăng tương đối **+25%** *(nguồn: lỗi scale/unit trong TAT-QA, ACL 2021; BizBench, ACL 2024)*.
2. **Bẫy kỳ báo cáo (`Q` vs `YTD`):** Doanh thu *riêng Quý 3* khác *lũy kế 9 tháng*; số dư *cuối năm* khác dòng phát sinh *cả năm* *(nguồn: VAS 27 — BCTC giữa niên độ; Thông tư 200/2014/TT-BTC)*.
3. **Bẫy ngành & phạm vi sở hữu:** Ngân hàng không có "Doanh thu thuần" mà dùng *Thu nhập lãi thuần*; ROE *cổ đông mẹ* khác ROE *toàn tập đoàn* *(nguồn: Thông tư 49/2014/TT-NHNN; Thông tư 202/2014/TT-BTC)*.
4. **Bẫy phiên bản báo cáo:** Số liệu quý công bố ban đầu và số liệu sau kiểm toán/điều chỉnh hồi tố có thể chênh lệch dù cùng công thức *(nguồn: VAS 29; Thông tư 96/2020/TT-BTC, Khoản 5 Điều 14)*.

---

## Slide 4 · Thiết kế nghiên cứu & Tách biệt 5 vai trò *(0:40)*
**Làm sao đánh giá công bằng, tránh tình trạng "vừa đá bóng vừa thổi còi"?**

- Nhóm tổ chức quy trình **5 vai trò độc lập** xuyên suốt dự án:
  - **Dữ liệu & ETL (TV1):** Chuẩn hóa kho dữ liệu và kho PDF gốc.
  - **Lớp ngữ nghĩa & Hệ quy tắc (TV2):** Đóng gói công thức kế toán Việt Nam.
  - **Mô hình LLM, Sandbox & Demo (TV3):** Phát triển pipeline AI và giao diện.
  - **Benchmark & Giữ đề (TV4):** Soạn câu hỏi, tính đáp án độc lập và **giữ kín tập kiểm tra**.
  - **Kiểm toán & Bộ chấm (TV5):** Kiểm tra dữ liệu, chấm điểm độc lập và thống kê.
- **Ý nghĩa:** Người tối ưu mô hình không được nhìn thấy đề kiểm tra thật → kết quả phản ánh đúng năng lực thực tế.

---

## Slide 5 · Kiến thức NLP vận dụng (Phần 1: Từ câu hỏi sang phép tính) *(1:00)*
**Chúng em đã đối chứng 4 nhóm kỹ thuật NLP từ đơn giản đến nâng cao:**

- **1. Phân tích cú pháp theo luật (Rule-based Semantic Parsing — `B0`):**
  - *Cách làm:* Tách thực thể (mã, kỳ, chỉ số) bằng bộ luật tiếng Việt cố định.
  - *Vì sao dùng:* Làm mốc chuẩn (baseline) — nhanh, chính xác trên câu đơn, nhưng không hiểu được câu ghép mới.
- **2. Program of Thoughts / Sinh mã (Code Generation — `A`, `B`):**
  - *Cách làm:* Để LLM tự viết mã Python/Pandas (chạy trong Sandbox an toàn) thay vì tự nhẩm số.
  - *Vì sao dùng:* Tách lập luận ngôn ngữ khỏi tính toán số học.
- **3. Sinh truy vấn có cấu trúc (Structured Output JSON — `C1`, `C2.1`):**
  - *Cách làm:* Ép LLM điền vào khuôn JSON định sẵn thay vì viết code tự do.
  - *Vì sao dùng:* Loại bỏ hoàn toàn lỗi cú pháp lập trình.
- **4. Phân rã câu hỏi nhiều bước (Question Decomposition — `C2.2`):**
  - *Cách làm:* Tách câu hỏi phức hợp thành chuỗi câu hỏi con phụ thuộc nhau (`Q1 → Q2 → ...`).
  - *Vì sao dùng:* Giải quyết các câu hỏi ghép mà truy vấn đơn không biểu đạt được.

---

## Slide 6 · Kiến thức NLP vận dụng (Phần 2: Kiểm soát lỗi & Đánh giá) *(0:50)*
**Ba kỹ thuật NLP cốt lõi giúp hệ thống "an toàn" và đánh giá tin cậy:**

- **Kiểm chứng Neuro-symbolic & Tự sửa có kiểm soát (Verifier + Self-Repair):**
  - Kết hợp khả năng hiểu ngôn ngữ của LLM với bộ kiểm tra ràng buộc nghiệp vụ trước khi tính; khi phát hiện lệch ý định tiếng Việt, trả phản hồi cụ thể để LLM tự sửa (tối đa 3 lượt).
- **Hỏi đáp có chọn lọc & Phát hiện mơ hồ (Selective QA):**
  - Thiết kế **6 trạng thái hành vi** — hệ thống được chấm điểm khi **biết hỏi lại** (câu mơ hồ) và **biết báo thiếu/từ chối** thay vì đoán bừa.
- **Đánh giá độ bền diễn đạt (Paraphrase Robustness) & Thống kê:**
  - Thử nghiệm trên nhiều bộ câu hỏi **đổi hoàn toàn cách diễn đạt tiếng Việt** để phát hiện quá khớp (overfitting); kiểm chứng đồng thuận gán nhãn (Cohen's Kappa) và lấy mẫu lại Bootstrap.

---

## Slide 7 · Kiến trúc hệ thống & Lớp ngữ nghĩa tài chính *(0:50)*
*(Chèn Hình `fig_architecture.png`)*

**Nguyên lý thiết kế cốt lõi: "LLM chỉ lo hiểu tiếng Việt — Mọi phép tính kế toán giao cho thư viện chuẩn."**

- **Lớp ngữ nghĩa tài chính (`Semantic Layer`):** Đóng gói **14 chỉ số chính thức** (doanh thu, lợi nhuận, biên LN, ROE, ROA, nợ/vốn…) cùng bộ quy tắc xử lý ca khó (ngân hàng, vốn âm, kỳ lũy kế).
- **Truy vết tự động:** Mỗi con số tính ra đều tự động mang theo **công thức đã dùng** và **tọa độ ô dữ liệu gốc** trên báo cáo tài chính.
- **An toàn thực thi:** Mã AI sinh ra (nhánh A/B) bị cô lập hoàn toàn trong Sandbox; hệ quy tắc `B0` chạy từ gói đóng băng độc lập.

---

## Slide 8 · Dữ liệu VN30 & Kiểm toán nguồn gốc *(0:45)*
**Dữ liệu đầu vào sạch và minh bạch là nền tảng để hệ thống không bị "rác vào, rác ra".**

- **Phạm vi dữ liệu:** **26 doanh nghiệp VN30** đủ điều kiện (15 doanh nghiệp phi tài chính và 11 ngân hàng) trong hơn 5 năm (2020–2026).
- **Kiểm toán đối chiếu PDF gốc:**
  - Chọn ngẫu nhiên phân tầng **100 giá trị** đối chiếu tận mắt trên báo cáo PDF gốc → **96/100 khớp hoàn toàn**, 4 ca ngoại lệ được lập phiếu giải trình minh bạch.
  - Xác minh đầy đủ kho báo cáo PDF nguồn cho các tập kiểm tra giữ kín.
- **Bộ câu hỏi chuẩn (Benchmark):** Xây dựng từ cơ bản đến ghép phức hợp, tách bạch rõ ràng giữa tập phát triển (Dev), các bộ đổi cách diễn đạt và tập kiểm tra niêm phong.

---

## Slide 9 · Kết quả Giai đoạn 3: Phát hiện "Bùng nổ sai âm thầm" *(0:50)*
*(Chèn Hình trái `fig_gd3_gd4_results.png`)*

**Thử nghiệm mù trên 42 câu ghép phức hợp với mô hình nhỏ (`qwen2.5:3b`) cho thấy kết quả rất đáng chú ý:**

- **Nhánh A (LLM tự viết mã Pandas):**
  - Khi bật tự sửa lỗi kỹ thuật, tỷ lệ chạy ra được câu trả lời tăng vọt từ **23,8% lên 95,2%**.
  - **Nhưng toàn bộ 95,2% câu trả lời đó đều là SAI ÂM THẦM!**
  - *Bài học:* Vòng tự sửa chỉ vá được lỗi lập trình Python, hoàn toàn không sửa được hiểu sai nghiệp vụ tài chính.
- **Nhánh B & C1:** Tránh được bùng nổ sai âm thầm (C1 biết dừng lại báo *ngoài phạm vi*), nhưng **chưa giải được câu ghép nhiều bước** (C1 không biểu đạt được 20/27 cấu trúc câu ghép).

---

## Slide 10 · Cải tiến Giai đoạn 4: Cách C2.2 giải quyết bài toán *(0:50)*
**Từ 3 nguyên nhân gốc của GĐ3, nhóm thiết kế kiến trúc `C2.2` (trên mô hình `qwen2.5:7b`):**

1. **Phân rã câu hỏi thành kế hoạch nhiều bước:** Thay vì 1 truy vấn đơn, LLM chia câu hỏi tiếng Việt thành các bước tra cứu và ghép nối (`cộng, trừ, chia, bình quân, tăng trưởng, điểm %`).
2. **Bộ kiểm tra 2 tầng (Verifier) đứng gác trước khi tính:**
   - **Chặn cứng các lỗi tài chính nghiêm trọng:** nhầm số dư với lợi nhuận, dùng số bình quân khi đề đòi số cuối năm, chia ngược tử/mẫu, quên hỏi lại khi ROE mơ hồ.
   - **Gửi gợi ý sửa đích danh** từng bước sai cho LLM sửa lại (tối đa 3 lượt).
3. **Tính toán tất định:** Chỉ khi kế hoạch qua được Verifier, bộ thực thi mới tính số trên Lớp ngữ nghĩa và gắn nguồn.

---

## Slide 11 · Kết quả đột phá của C2.2 ở Giai đoạn 4 *(1:00)*
*(Chèn Hình phải `fig_gd3_gd4_results.png` và `fig_dev38_and_paraphrase.png`)*

**`C2.2` cải thiện vượt bậc cả độ chính xác lẫn độ an toàn (triệt tiêu sai âm thầm):**

- **Trên bộ câu ghép gốc (Dev-27):**
  - Hệ quy tắc `B0`: **2/27** đúng (9 sai âm thầm).
  - Truy vấn đơn `C2.1`: **11/27** đúng (13 sai âm thầm).
  - **`C2.2`:** đạt ổn định **21/27 đúng hành vi** và **0 sai âm thầm** (chạy lặp 2 lần trùng nhau tuyệt đối).
- **Khả năng tổng quát hóa khi đổi hoàn toàn cách hỏi (Bộ D chưa từng lộ):**
  - Ban đầu hệ thống từng tụt mạnh khi đổi cách diễn đạt (`9/27`), nhưng sau khi sửa Verifier theo cấu trúc nghiệp vụ, **`C2.2` giữ vững 19/27 đúng** (chỉ giảm 2 câu, chỉ còn 2 sai âm thầm).
- **Trên bộ câu tra cứu chuẩn (Dev-38):** Đạt **33/38** theo nhãn lịch sử và **38/38 (0 sai âm thầm)** khi chấp nhận kỳ tương đương cho 5 câu ROE.

---

## Slide 12 · Demo ứng dụng truy vết nguồn (Mục tiêu M5) *(0:45)*
**Minh bạch hóa câu trả lời AI để người dùng tự kiểm chứng trong vài giây:**

- Giao diện tương tác (Streamlit) cho phép nhập câu hỏi tiếng Việt và hiển thị đồng thời **5 thành phần**:
  1. **Câu hiểu lại:** Hệ thống đang hiểu mã nào, kỳ nào, phạm vi cổ đông nào.
  2. **Kết quả số:** Kèm đơn vị rõ ràng, kỳ và phiên bản báo cáo.
  3. **Công thức & các bước tính:** Minh bạch từng phép toán trung gian.
  4. **Cảnh báo cụ thể & Miễn trừ đầu tư:** Chỉ rõ ô thiếu/mơ hồ nếu có.
  5. **Truy vết về PDF gốc:** Hiển thị mã báo cáo, trang và dòng tương ứng + xuất tệp tái lập kết quả.

> *(Khi trình bày: chiếu 1 ảnh chụp màn hình Demo hoặc chạy live 1 câu tính toán + 1 câu hỏi lại ROE).*

---

## Slide 13 · Kết luận, Giới hạn & Hướng phát triển *(0:45)*
- **Kết quả tổng thể:** Hoàn thành đầy đủ nền tảng kỹ thuật theo **5 mục tiêu M1–M5** (dữ liệu kiểm toán PDF, lớp ngữ nghĩa 14 chỉ số, bộ chuẩn chống rò rỉ, đối chứng GĐ3–GĐ4 và Demo truy vết).
- **Thông điệp cốt lõi:** Với bài toán NLP tài chính, **phân rã kế hoạch có cấu trúc kết hợp kiểm chứng nghiệp vụ (`C2.2`)** giúp giảm mạnh **sai âm thầm** so với để LLM tự viết mã (`A`).
- **Giới hạn trung thực:** Phạm vi 26 mã VN30 & 9 họ câu; một số chỉ tiêu nợ ngân hàng chưa có trong dữ liệu khóa; kết quả LLM vẫn nhạy với môi trường phần cứng/phiên bản chạy.
- **Hướng phát triển:** Kết hợp định tuyến lai (`B0` cho câu đơn + `C2.2` cho câu ghép) để tăng tốc độ; mở rộng kiểm thử loại bỏ thành phần (ablation) và cập nhật đa phiên bản báo cáo tự động.

**Cảm ơn thầy/cô và các bạn đã lắng nghe!**

---

## Phụ lục chuẩn bị cho 5 phút Q&A (Câu hỏi hay gặp & ý trả lời nhanh)

1. **Vì sao GĐ3 đạt 0% mà sang GĐ4 lại lên được 21/27 và 19/27?**
   > GĐ3 dùng mô hình nhỏ 3B, ngôn ngữ truy vấn cũ không có bước trung gian (không viết được 20/27 câu ghép) và dữ liệu ban đầu bị lệch phiên bản báo cáo. GĐ4 nâng lên 7B, đồng bộ dữ liệu và đổi sang kiến trúc phân rã kế hoạch nhiều bước + Verifier 2 tầng (`C2.2`).
2. **Làm sao biết Verifier không bị "học thuộc" câu Dev?**
   > Nhóm đã tự tạo nhiều bộ câu hỏi đổi hoàn toàn cách diễn đạt tiếng Việt và giữ kín bộ cuối cùng (Bộ D) với người lập trình. `C2.2` vẫn giữ được **19/27** (chỉ giảm 2 câu so với gốc), chứng tỏ khả năng khái quát hóa thật.
3. **Tại sao không dùng RAG văn bản thuần hay Text-to-SQL?**
   > RAG văn bản thuần dễ sai số học và công thức kế toán; Text-to-SQL với mô hình 7B chưa tinh chỉnh vẫn dễ sai định nghĩa nghiệp vụ & đơn vị; còn đưa bảng thô vào prompt bị vượt xa giới hạn ngữ cảnh. `C2.2` + Lớp ngữ nghĩa khóa chặt công thức và giữ được truy vết PDF.
4. **Điểm mạnh nhất về phương pháp đánh giá của nhóm là gì?**
   > Tách **sai âm thầm** khỏi lỗi chạy, tách **5 vai trò độc lập** chống lộ đề, kiểm toán thủ công 100 mẫu PDF gốc và dùng kiểm định Bootstrap theo họ câu thay vì gộp lượt chạy.
5. **Hệ thống này đã dùng đầu tư thực tế được chưa?**
   > Chưa dùng trực tiếp để ra quyết định đầu tư (luôn có cảnh báo miễn trừ), nhưng cơ chế truy vết về đúng trang/dòng PDF gốc giúp người dùng kiểm chứng lại con số rất nhanh thay vì tin mù quáng vào AI.
