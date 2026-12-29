# Kịch bản 13 slide: mỗi người trình bày một phần liên tiếp

Bám nội dung `slide-bao-cao-cuoi-ky-vn30.md`, giữ đủ 13 slide, đổi thứ tự để cả 5 người nói liền phần của mình. Bản này thay cách phân công đan xen trong kế hoạch trước. Đọc lời nói và tập chỉ hình; không đưa toàn bộ lời đọc lên slide.

**Thứ tự người nói: Hiền → Chi → Cúc → Lanh → Linh.** Chỉ chuyển người 4 lần. Linh kết luận luôn, không gọi Hiền/Chi quay lại. Trước buổi trình bày thống nhất một người ngồi máy bấm slide/video theo hiệu lệnh; người thuyết trình không phải qua lại bàn điều khiển.

**Tổng dự kiến 9:30, đã gồm video 2:30; còn 0:30 đệm.** Thời gian trong bảng là mốc tổng duyệt, không phải yêu cầu mọi câu phải đọc thật nhanh. Đo lại bằng một lần tập có video; cắt phần bổ sung nếu quá giờ.

## 1. Thứ tự slide mới và đối chiếu slide cũ

| Mới | Lấy từ slide cũ | Nội dung | Người | Thời lượng | Mốc trên đồng hồ |
|---:|---:|---|---|---:|---|
| 1 | 1 | Trang bìa | Hiền | 0:15 | 0:00–0:15 |
| 2 | 2 | Vấn đề: sai âm thầm | Hiền | 0:35 | 0:15–0:50 |
| 3 | 4 | Thiết kế nghiên cứu và 5 vai trò | Hiền | 0:25 | 0:50–1:15 |
| 4 | 3 | Bốn bẫy ngôn ngữ và tài chính | Chi | 0:30 | 1:15–1:45 |
| 5 | 8 | Dữ liệu VN30 và kiểm toán nguồn | Chi | 0:35 | 1:45–2:20 |
| 6 | 5 | NLP: từ câu hỏi đến phép tính | Cúc | 0:45 | 2:20–3:05 |
| 7 | 7 | Kiến trúc và lớp ngữ nghĩa | Cúc | 0:35 | 3:05–3:40 |
| 8 | 6 | NLP: kiểm soát lỗi và hỏi lại | Lanh | 0:35 | 3:40–4:15 |
| 9 | 10 | C2.2: kế hoạch nhiều bước có kiểm tra | Lanh | 0:40 | 4:15–4:55 |
| 10 | 12 | Video demo M5 | Lanh | 2:30 | 4:55–7:25 |
| 11 | 9 | Kết quả GĐ3: lỗi chạy và sai âm thầm | Linh | 0:40 | 7:25–8:05 |
| 12 | 11 | Kết quả GĐ4 và độ bền diễn đạt | Linh | 1:00 | 8:05–9:05 |
| 13 | 13 | Kết luận, giới hạn và hướng phát triển | Linh | 0:25 | 9:05–9:30 |

Luồng lập luận: **bài toán và cách nghiên cứu → dữ liệu/khó khăn → biểu diễn NLP và kiến trúc → cơ chế kiểm tra và sản phẩm → bằng chứng định lượng và kết luận**. Đặt demo trước kết quả để Lanh nói liền phần kỹ thuật/sản phẩm; sau đó Linh nối từ “vận hành ra sao” sang “đo được hiệu quả thế nào”.

## 2. Hiền — Slide 1 đến 3 — 0:00–1:15

### Slide 1 · Trang bìa — 15 giây

Giữ tên đề tài và tên đủ 5 thành viên; sửa “Linh” thành “Vũ Hoàng Diệu Linh”. Không đọc tên từng người hay toàn bộ dòng cơ quan.

**Lời nói:**

> Chúng em xin trình bày đề tài trợ lý hỏi đáp dữ liệu tài chính tiếng Việt trên báo cáo doanh nghiệp VN30. Nhóm tập trung vào việc trả lời có phép tính kiểm tra được, biết hỏi lại và có nguồn đối chiếu.

Chuyển sang slide 2 ngay sau câu cuối, chưa chuyển người.

### Slide 2 · Vấn đề: một con số hợp lý vẫn có thể sai — 35 giây

Trên slide giữ định nghĩa sai âm thầm, một ví dụ ngân hàng và mục tiêu sản phẩm. Tránh kết luận mọi AI khác đều tự thay chỉ tiêu.

**Lời nói:**

> Trong hỏi đáp tài chính, một con số trông hợp lý vẫn có thể sai vì chọn nhầm kỳ, đơn vị hoặc công thức. Nhóm gọi các đầu ra sai mà không có cảnh báo định vị phù hợp là sai âm thầm theo hợp đồng đánh giá. Ví dụ, khi hỏi doanh thu thuần của ngân hàng, hệ thống cần làm rõ người dùng muốn chỉ tiêu nào, thay vì tự chọn thu nhập lãi thuần. Vì vậy, nhóm quan tâm cả khả năng tính đúng và hành vi khi câu hỏi chưa rõ.

### Slide 3 · Thiết kế nghiên cứu và 5 vai trò — 25 giây

Dùng hình 5 vai trò cũ; không đọc đủ bảng nhiệm vụ. Nhấn dữ liệu, Gold và người tối ưu mô hình được phân công riêng.

**Lời nói:**

> Để đánh giá có kiểm soát, nhóm chia năm vai trò: dữ liệu, lớp ngữ nghĩa, mô hình, giữ bộ câu hỏi và kiểm định độc lập. Gold, tức đáp án chuẩn, được tính và rà riêng; tập phát triển được tách khỏi tập kiểm tra. Người tối ưu mô hình không dùng Test để sửa hệ thống. Trước hết, Chi sẽ trình bày dữ liệu và những khác biệt tài chính cần xử lý.

**Chuyển người lần 1: Hiền → Chi.**

## 3. Chi — Slide 4 đến 5 — 1:15–2:20

### Slide 4 · Bốn bẫy ngôn ngữ và tài chính — 30 giây

Giữ bốn ô của slide cũ: đơn vị, kỳ, ngành/phạm vi sở hữu, phiên bản báo cáo. Các trích dẫn giữ nhỏ trên slide/notes; không đọc số thông tư trong 30 giây.

**Lời nói:**

> Dữ liệu tài chính có bốn điểm dễ gây hiểu sai. Tăng từ hai mươi lên hai mươi lăm phần trăm là tăng năm điểm phần trăm, khác tăng tương đối hai mươi lăm phần trăm. Quý riêng khác lũy kế; chỉ tiêu ngân hàng và phạm vi cổ đông cũng cần xác định. Cuối cùng, cùng một năm nhưng số công bố ban đầu và số sau kiểm toán có thể khác nhau.

### Slide 5 · Dữ liệu VN30 và kiểm toán nguồn — 35 giây

Giữ số 26 mã, giai đoạn 2020–2026, kiểm toán 100 giá trị. Có thể ghi nhỏ 15 phi tài chính/11 ngân hàng. Tỷ lệ kiểm toán là của mẫu, không phải tỷ lệ đúng toàn kho.

**Lời nói:**

> Kho dữ liệu bao phủ hai mươi sáu mã đủ điều kiện trong VN30, giai đoạn 2020 đến 2026. Mỗi ô giữ thông tin mã, kỳ, phiên bản báo cáo và nguồn. Nhóm kiểm toán một trăm giá trị theo mẫu phân tầng, đạt chín mươi sáu ca theo hồ sơ đã giải trình; các ngoại lệ được ghi riêng. Trên dữ liệu này, Cúc sẽ trình bày cách chuyển câu hỏi tiếng Việt thành phép tính.

**Chuyển người lần 2: Chi → Cúc.**

## 4. Cúc — Slide 6 đến 7 — 2:20–3:40

### Slide 6 · NLP: từ câu hỏi đến phép tính — 45 giây

Giữ bốn nhóm kỹ thuật trên slide cũ. Có thể dùng bốn dòng hoặc bốn ô: B0; A/B; C1/C2.1; C2.2. Sửa câu “loại bỏ hoàn toàn lỗi cú pháp” thành “ràng buộc cấu trúc đầu ra và phát hiện lỗi”.

**Lời nói:**

> Về NLP, bước đầu là nhận diện mã chứng khoán, kỳ, chỉ số và phạm vi sở hữu. Nhóm đối chứng bốn cách biểu diễn. B0 dùng luật tiếng Việt. A để LLM viết Pandas; B để LLM viết mã gọi hàm ngữ nghĩa. C1 và C2.1 chuyển câu hỏi thành truy vấn JSON có cấu trúc. C2.2 biểu diễn thêm các bước trung gian phụ thuộc nhau. Các cách này cho phép tách việc hiểu ngôn ngữ khỏi tính toán, đồng thời kiểm tra mô hình đang yêu cầu thực hiện phép tính nào.

### Slide 7 · Kiến trúc và lớp ngữ nghĩa — 35 giây

Dùng sơ đồ kiến trúc cũ; chỉ rõ A đọc bảng rộng, B/B0/C đi qua API ngữ nghĩa và FactStore. Không vẽ mọi nhánh đều đọc trực tiếp bảng dài, không nói mọi phương pháp đều bị khóa vào công thức semantic layer. Nhãn số dòng phải gắn đúng phiên bản Snapshot.

**Lời nói:**

> Trên sơ đồ, A tính trực tiếp bằng Pandas trên bảng rộng; B gọi thư viện chỉ số, còn B0 và C dùng truy vấn qua lớp ngữ nghĩa. Lớp này chuẩn hóa mười bốn chỉ số chính cùng quy tắc về kỳ và ngành, đồng thời giữ các ô đầu vào để đối chiếu nguồn. Tuy nhiên, kế hoạch vẫn có thể hiểu sai ý hỏi. Lanh sẽ trình bày cách C2.2 kiểm tra và sửa kế hoạch trước khi thực thi.

**Chuyển người lần 3: Cúc → Lanh.**

## 5. Lanh — Slide 8 đến 10 — 3:40–7:25

### Slide 8 · NLP: kiểm soát lỗi và hỏi lại — 35 giây

Giữ ba nhóm từ slide cũ: verifier/repair, hỏi đáp có chọn lọc, độ bền diễn đạt. Mục đích slide này là nguyên tắc; slide kế tiếp mới là ví dụ kế hoạch cụ thể.

**Lời nói:**

> C2.2 kết hợp khả năng hiểu câu của LLM với các kiểm tra được lập trình. Khi kế hoạch vi phạm ràng buộc, hệ thống trả thông báo để mô hình sửa trong ngân sách tối đa ba lượt gọi. Hệ thống cũng có thể hỏi lại hoặc báo thiếu dữ liệu. Để kiểm tra sự phụ thuộc vào cách đặt câu, nhóm đánh giá thêm các bộ đổi cách diễn đạt và chấm cả hành vi, thay vì chỉ đếm số câu trả ra được một con số.

### Slide 9 · C2.2: kế hoạch nhiều bước có kiểm tra — 40 giây

Giữ slide C2.2 cũ nhưng dùng ví dụ cụ thể thay danh sách dài. Vẽ 4 bước: tra doanh thu → tra lợi nhuận gộp → lấy hiệu để được giá vốn → chia lợi nhuận gộp cho giá vốn. Bên cạnh là parser → verifier → executor; phản hồi lỗi quay về LLM.

**Lời nói:**

> Ví dụ hỏi lợi nhuận gộp chiếm bao nhiêu phần trăm giá vốn, mô hình phải tra doanh thu và lợi nhuận gộp, lấy hiệu để tính giá vốn, rồi mới chia. Parser kiểm cấu trúc kế hoạch; verifier kiểm các ràng buộc về phép tính, chỉ tiêu và kỳ theo quy tắc đã xây dựng. Kế hoạch hợp lệ được chuyển sang bộ thực thi để tính và gắn nguồn. Video sau minh họa giao diện kiểm tra các bước này; phần đánh giá LLM được trình bày riêng sau video.

### Slide 10 · Demo M5 — video 2 phút 30 giây

Mở video ngay, không đọc lại năm thành phần bằng một lượt nói riêng. Lời đọc của Lanh trong video là phần thuyết trình của Lanh. Người ngồi máy phát video từ đầu và chuyển sang slide 11 khi hết.

Dùng nguyên [kịch bản quay demo 2:30](kich-ban-quay-demo-2-phut-30-20261229.md):

| Mốc trong video | Cảnh |
|---|---|
| 0:00–0:12 | Giới thiệu Offline JSON, kế hoạch dựng sẵn |
| 0:12–0:55 | AAA giả lập, 4 bước, kết quả khoảng 42,86% |
| 0:55–1:30 | FPT trên Snapshot thật, khoảng 28,68%, công thức và ô nguồn |
| 1:30–1:55 | Hỏi lại SYN_BANK/FY2024 |
| 1:55–2:20 | Thiếu dữ liệu tại thời điểm hỏi |
| 2:20–2:30 | Xuất hồ sơ JSON |

Không gọi các nút preset là LLM vừa sinh kế hoạch. Không hứa mở đúng PDF nếu chưa có locator đã kiểm khớp. Video được dùng để minh họa chức năng; số liệu hiệu quả lấy từ thí nghiệm chấm độc lập.

**Chuyển người lần 4: Lanh → Linh.** Linh nối ngay bằng câu mở slide 11; không cần Lanh nói thêm một đoạn sau video.

## 6. Linh — Slide 11 đến 13 — 7:25–9:30

### Slide 11 · Kết quả GĐ3: chạy được chưa đồng nghĩa đúng — 40 giây

Dùng biểu đồ GĐ3 cũ nhưng hiển thị rõ `42 câu Test ghép · Qwen 3B · 3 seed · scorer v1.2`. Trọng tâm là A trước/sau sửa: tỷ lệ trả lời và sai âm thầm 23,8% → 95,2%. Không trộn với các bảng phiên bản chấm cũ.

**Lời nói:**

> Video cho thấy cách hệ thống vận hành. Về hiệu quả, nhóm đánh giá bằng log được chấm độc lập. Ở Giai đoạn 3, trên bốn mươi hai câu Test ghép với mô hình ba tỷ tham số, A tăng tỷ lệ trả lời từ hai mươi ba phẩy tám lên chín mươi lăm phẩy hai phần trăm sau tự sửa. Tuy nhiên, các đầu ra đó đều không đạt Gold và bị chấm sai âm thầm. Kết quả cho thấy sửa lỗi chạy chưa đủ để bảo đảm đáp án đúng.

### Slide 12 · Kết quả GĐ4 và độ bền diễn đạt — 60 giây

Giữ nội dung kết quả GĐ4 cũ, đổi tiêu đề từ “đột phá/triệt tiêu sai âm thầm” sang “Kết quả C2.2 và độ bền diễn đạt”. Bảng chính nên có mẫu số rõ ràng:

| Tập | Hệ thống | Đúng hành vi | Đúng số | Sai âm thầm |
|---|---|---:|---:|---:|
| Dev-27 gốc | B0 | 2/27 | 2/23 | 9/27 |
| Dev-27 gốc | C2.1 | 11/27 | 7/23 | 13/27 |
| Dev-27 gốc | C2.2 | **21/27** | **17/23** | **0/27** |
| Bộ D đổi cách hỏi | C2.2 | **19/27** | **15/23** | **2/27** |

Ghi một dòng nhỏ bên dưới: `Dev-38: 33/38 theo Gold lịch sử; 38/38 khi nhận hai nhãn kỳ ROE cho đúng 5 ID`. Không lấy điểm có điều kiện làm cột chính thay số lịch sử. Các kết quả GĐ4 nêu ở đây là Dev và bộ diễn đạt lại; không đổi tên thành Test 36 câu.

**Lời nói:**

> Ở Giai đoạn 4, trên cùng Dev-27 và mô hình bảy tỷ tham số, B0 đúng hai câu, C2.1 đúng mười một câu, còn C2.2 đúng hai mươi mốt câu về hành vi, trong đó mười bảy trên hai mươi ba câu số đúng và không có sai âm thầm. Bốn câu còn lại của bộ là hỏi lại hoặc thiếu dữ liệu. Khi đổi cách hỏi ở bộ D, C2.2 còn mười chín câu hành vi đúng và hai sai âm thầm. Trên Dev-38, điểm là ba mươi ba trên ba mươi tám theo nhãn lịch sử; ba mươi tám khi chấp nhận hai nhãn kỳ tương đương cho năm câu ROE đã được rà nguồn. Nhóm công bố cả hai cách chấm.

Ghi chú cho Linh khi vấn đáp, không đọc hết trong một phút:

- Hai lượt gốc trùng quyết định ở cùng seed/máy, không chứng minh ổn định trên mọi seed/phần cứng.
- GĐ3 và GĐ4 khác mô hình, dữ liệu và bộ câu; không quy toàn bộ tăng điểm cho kiến trúc. Đối chứng C2.1/C2.2 trong GĐ4 gần mục tiêu so sánh hơn, nhưng còn khác prompt/verifier.
- Dev-38 có năm output đúng value nhưng lệch kỳ; việc nhận hai nhãn có hồ sơ quyết định. Luôn giữ số theo Gold lịch sử.
- Faithfulness chưa đo bằng hoán đổi thực thể/giá trị; có truy vết không đồng nghĩa đã có chỉ số faithfulness.

### Slide 13 · Kết luận, giới hạn và hướng phát triển — 25 giây

Giữ slide kết cũ nhưng chỉ để một đóng góp, ba giới hạn ngắn và một hướng phát triển. Không tuyên bố đã hoàn tất điểm phiên mù 36 câu nếu chưa có bảng chấm cuối được xác minh.

**Lời nói:**

> Đóng góp của nhóm là kết hợp biểu diễn câu hỏi thành kế hoạch có kiểm tra với dữ liệu và nguồn đối chiếu. Kết quả cải thiện trong phạm vi đã đo, nhưng còn giới hạn về họ câu, dữ liệu và độ bền diễn đạt. Hướng tiếp theo là mở rộng kiểm thử và kết hợp hệ luật với mô hình nhiều bước. Chúng em cảm ơn thầy cô và xin nhận câu hỏi.

Linh kết thúc luôn; cả nhóm sẵn sàng vấn đáp tại chỗ, không chuyển người để nói lại phần kết.

## 7. Chốt cách dựng và tổng duyệt

1. Người dựng slide chuyển thứ tự theo cột “Lấy từ slide cũ”; mọi nội dung gốc vẫn có chỗ. Chỉ đổi tiêu đề/câu khẳng định để khớp bằng chứng, không tạo thêm một bộ bài nói khác.
2. Ghi nhỏ tên người phụ trách trong notes của các slide; nhóm tập theo các khối 1–3, 4–5, 6–7, 8–10, 11–13.
3. Các câu chuyển người đã nằm trong thời gian của slide cuối khối. Không thêm giới thiệu lại tên đề tài khi nhận phần.
4. Video 2:30 phải chạy từ đầu tới cuối trong buổi tổng duyệt. Không cộng riêng “10 phút nói + 2:30 video”.
5. Nếu vượt giờ, cắt phần trích dẫn pháp lý nói miệng, danh sách nhiệm vụ 5 vai trò, các vòng sửa cũ và chỉ số phụ; giữ ví dụ NLP, bảng kết quả chính và giới hạn.
6. Khi hỏi đáp, Hiền điều phối nếu cần: Chi trả dữ liệu/nguồn; Cúc lớp ngữ nghĩa/B0/C; Lanh LLM/verifier/demo; Linh cách chấm/thống kê. Quy tắc mỗi người nói một khối áp dụng phần trình bày; vấn đáp trả theo chuyên môn.
