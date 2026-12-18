# Kế hoạch cải thiện độ đúng của trợ lý tài chính

Đề xuất ngày 18/12/2026 cho 10 ngày làm việc. N1 là ngày nhóm bắt đầu. Nhóm sẽ duyệt các mốc và ngưỡng đề xuất trước khi chạy. Điểm GĐ3 và lần chạy hậu kiểm C2.0 là hai mốc riêng.

## 1. Ưu tiên và căn cứ

Mục tiêu đầu tiên là trả lời được câu ghép trên dữ liệu kiểm chứng được, đồng thời giảm số câu sai âm thầm. Nhóm tập trung phát triển nhánh C. B0, A và B làm đối chứng cố định trong đợt này. Nếu tiến độ chậm, giảm số cấu hình mô hình thử trên Dev trước khi giảm thời gian rà nguồn và kiểm thử độc lập.

**Phiên hậu kiểm đã hoàn tất 798/798 lượt** trên 42 câu, 9 họ, Snapshot v2.0 và Gold v1.2. B0 chạy 42 lượt. Mỗi chế độ của A, B, C chạy 126 lượt với seed 11, 22, 33. SHA-256 báo cáo `score-final.json` là `11279d09313716299431f2bcd7cb50603c9d4beded3d72aeb269a15ba2f8ea96`. Bảng dưới dùng kết quả hậu kiểm trong `runs/phase4/slide12-replay-001/`.

| Quan sát | Việc cần kiểm chứng |
|---|---|
| Độ đúng câu trả lời (A−W)/N bằng 0% ở cả 7 cấu hình. Độ đúng hành vi của B0 đạt 2/42 và A sau sửa đạt 3/126. | Linh báo cáo riêng hành động đúng, chẳng hạn hỏi lại khi cần. Ghi rõ bộ chấm tính cả bảng rỗng hợp lệ vào số lượt trả lời. |
| C2.0 sau sửa có 91 lượt ngoài phạm vi, 12 lượt hỏi lại và 23 lượt trả số. Cả 23 lệch nhãn kỳ so với Gold, trong đó 8 lượt còn lệch đơn vị. | So sánh kỳ người hỏi yêu cầu, kỳ lấy dữ liệu và kỳ xuất ra. Kiểm xem sai nhãn hay sai dữ liệu thực dùng. Các nhóm lỗi có thể trùng nhau. |
| Trong 11 câu có thể tái tạo Gold từ Snapshot, C2.0 sau sửa có 27/33 lượt ngoài phạm vi, 3 hỏi lại, 3 trả số lệch kỳ. | Viết truy vấn chuẩn trước rồi thử mô hình trên Dev tương đương. Đây là cách phân biệt lỗi hiểu câu và thiếu phép toán. |
| A sau sửa có 93 đầu ra trạng thái ok và 24 bảng rỗng, tổng 117/126 lượt sai âm thầm. B sau sửa còn 89 lỗi runtime và 6 lỗi đọc JSON. | Lanh phân nhóm lỗi giao diện và hành vi. Giữ thời gian phát triển chính cho C. |
| Dùng công thức Gold trên Snapshot v2.0 cho 11 câu khớp, 25 lệch, 4 thiếu đầu vào và 2 câu cần làm rõ. | Chi và Hiền kiểm riêng nguồn, phiên bản, ô thiếu. Số 11/42 là độ khớp khi tái tính, không phải điểm mô hình. |

C2.1 hiện tách biểu thức thành các lượt tra chỉ tiêu sau khi mô hình sinh công thức. Trên ba ví dụ giả lập đã dùng để phát triển, bộ thực thi nhận công thức chuẩn tính đúng 3/3, mô hình sinh đúng 1/3 ở lần đầu. Hướng thử tiếp theo là phân rã câu tiếng Việt thành các truy vấn con trước khi tính. Cần đo hiệu quả của bước này trên dữ liệu mới.

## 2. Việc từng người

### Chi · TV1 · Dữ liệu và phiên bản báo cáo

- **N1–N2.** Nhận từ Hiền danh sách ô cần rà đã gộp trùng. Với mỗi ô, ghi mã, khoản mục, kỳ, phạm vi hợp nhất, nguồn, trang, ngày công bố, phiên bản, giá trị và các câu bị ảnh hưởng. Đánh dấu riêng bản công bố gốc, kiểm toán, trình bày lại, thiếu nguồn và khác đơn vị.
- **N3–N4.** Áp dụng chung quy tắc phiên bản mới nhất đã công bố đến ngày hỏi. Khi có nhiều bản cùng ngày, áp dụng thứ tự phiên bản đã ghi trong manifest. Kiểm tra cả đầu kỳ, cuối kỳ và cột so sánh. Nếu một giá trị chưa có bằng chứng, ghi thiếu cùng lý do. Chỉ suy ra giá trị khi có quy tắc được duyệt và lưu đủ đầu vào.
- **N5–N6.** Nếu cần sửa dữ liệu, phát hành ứng viên Snapshot riêng, ghi mã băm, thay đổi so với v2.0 và lệnh dựng lại. Đối chiếu bảng dài và bảng rộng tại cùng ngày hỏi. Phối hợp Linh lấy mẫu lại các ô đã đổi.
- **Bàn giao** bảng ngoại lệ theo ô và manifest cho Hiền, Cúc, Linh. Đạt khi cả 25 ca lệch và 4 ca thiếu đều có quyết định kèm bằng chứng hoặc trạng thái chưa xác minh. Một ô có thể ảnh hưởng nhiều câu. Dữ liệu riêng đi qua kênh nội bộ.

### Cúc · TV2 · Phép toán và thực thi truy vấn con

- **N1–N2.** Cùng Lanh chốt cấu trúc kế hoạch truy vấn gồm mã bước, thao tác, chỉ tiêu, doanh nghiệp, kỳ, đơn vị, bước phụ thuộc và bước trả kết quả. Quy định rõ cách biểu diễn số tại cuối kỳ, số phát sinh trong năm, TTM, phần trăm và điểm phần trăm.
- **N3–N4.** Xây bộ thực thi dùng lại Semantic Layer và các phép tính C2.1. Mỗi lượt tra có nguồn, mỗi phép tính ghi đầu vào và kết quả trung gian. Từ chối kế hoạch có vòng lặp, tham chiếu thiếu, phép toán ngoài danh mục, chia cho 0 hoặc cộng trừ sai đơn vị. Truyền trạng thái thiếu dữ liệu lên bước cuối.
- **N5–N6.** Với từng họ Dev, chạy kế hoạch chuẩn do người viết trước khi bật mô hình. Ghi bước đầu tiên sai. Nếu đọc đúng ô mà tính sai, sửa công thức. Nếu yêu cầu hợp lệ mà ngôn ngữ chưa hỗ trợ, ghi giới hạn và thêm phép tổng quát có kiểm thử. Bảo toàn mã và kỳ khi hỏi lại.
- **Bàn giao** đặc tả, bộ thực thi, truy vấn mẫu và test hồi quy cho Lanh và Linh. Mọi ca Dev đã xác minh phải tái tạo được kết quả hoặc hành động dự kiến bằng kế hoạch chuẩn trước khi đánh giá mô hình. Các ca vượt khả năng vẫn có dòng riêng trong bảng độ phủ.

### Lanh · TV3 · Hiểu câu, tạo kế hoạch và demo

- **N1–N2.** Cùng Cúc thiết kế bước phân rã. Tách ý định, mã, kỳ và phạm vi sở hữu trước khi sinh công thức. Chỉ cho mô hình chọn chỉ tiêu và phép toán hợp lệ. Trên Dev, lưu từng bước để tìm lỗi đầu tiên thay vì chỉ lưu kết quả cuối.
- **N3–N5.** Xây bản thử C2.2. Mô hình xuất kế hoạch các truy vấn con có phụ thuộc. Trình kiểm tra so mã, kỳ, hướng trừ, tử số, mẫu số và đơn vị với câu gốc. Khi sai, gửi lại đúng lỗi và chỉ cho sửa trong ngân sách đã chốt. Hỏi lại khi có nhiều cách hiểu hợp lệ. Phân biệt thiếu dữ liệu với thiếu khả năng biểu đạt.
- **N6–N7.** Chạy đối chứng C2.1 và C2.2 trên cùng Dev, cùng Snapshot, qwen2.5:3b, seed, số lần gọi tối đa và điều kiện phần cứng. So riêng lần đầu và sau sửa. Nếu mô hình vẫn thường chọn sai dù kế hoạch chuẩn chạy được, thử thêm một mô hình lớn hơn trên cùng Dev và ghi chi phí.
- **N8–N10.** Đóng gói lệnh chạy và demo. Hiển thị câu hiểu lại, mã và kỳ, từng phép tính, cảnh báo, ô nguồn và phiên bản báo cáo. Bàn giao cấu hình, mã băm, thời gian và log cho Linh. Cần tái hiện được ít nhất một ca đúng, một ca hỏi lại và một ca thiếu dữ liệu.

### Hiền · TV4 · Thiết kế bộ câu và phân tích lỗi

- **N1.** Lập sổ 42 câu cũ theo bốn nhóm 11/25/4/2. Với 11 câu khớp nguồn, ghi chỉ tiêu, kỳ, công thức chuẩn và bước đầu tiên hệ thống lệch. Gửi Chi danh sách ô duy nhất cần đối chiếu. Gửi Cúc và Lanh thống kê lỗi cùng ví dụ Dev mới.
- **N2–N4.** Soạn thêm 27 câu Dev, mỗi họ 3 câu. Mỗi họ có một câu cơ bản, một câu nhiều bước và một biến thể thay kỳ, đơn vị hoặc phạm vi. Chuẩn bị lời giải theo từng bước, giá trị trung gian, ô nguồn, hành động kỳ vọng và dung sai. Giữ 38 câu Dev hiện có để kiểm hồi quy.
- **N2–N5.** Bàn giao cuốn chiếu cho Linh 36 câu giữ riêng, mỗi họ 4 câu. Dành 6 cặp đối lập trong 36 câu để kiểm tra thay đổi ý nghĩa khi đổi một điều kiện. Phân bố câu có đáp án, câu thiếu dữ liệu và câu cần hỏi lại. So trùng nhiệm vụ với pilot, Dev và Test cũ. Hai cách hỏi chỉ đổi mã hay đổi vài chữ vẫn có thể trùng nhiệm vụ.
- **N7–N9.** Linh tính lại độc lập trước khi khóa. Chốt riêng hash câu hỏi, Gold, Snapshot và bộ chấm. Chạy phiên mới sau khi khóa cấu hình. Chỉ giao câu hỏi cho runner và gửi riêng log cho Linh. Nếu có sự cố, ghi biên bản và giữ cả phiên lỗi.
- **N10.** Viết bảng so sánh và ví dụ phân tích lỗi. Tách kết quả trên 42 câu đã mở, Dev và bộ giữ riêng. Bàn giao sổ lỗi, bộ câu, hồ sơ niêm phong và phần báo cáo benchmark.

### Linh · TV5 · Kiểm định độc lập và chấm điểm

- **N1–N2.** Chốt công thức chấm, danh sách nhãn và quy tắc dung sai. Viết mẫu kiểm cho đúng số sai kỳ, sai đơn vị, sai mã, thiếu ô, bảng rỗng, hỏi thừa và hỏi lại đúng. Kiểm rõ khi nào kỳ tính TTM tương ứng với yêu cầu năm tài chính. Lưu lý do cho từng trường hợp được chấp nhận.
- **N3–N6.** Dùng PDF và quy tắc phiên bản của Chi để tính độc lập 36 câu mới trước khi xem lời giải Hiền. Lưu hai bản nhãn ban đầu, xử lý từng bất đồng. Rà ô đầu vào lẫn phép tính, đặc biệt các câu nhiều kỳ và đơn vị điểm phần trăm.
- **N7–N9.** Kiểm hash, trình chạy sạch, số lượt và ngân sách. Chấm bằng cùng một scorer cho hai phiên bản. Báo số đúng, sai âm thầm, hỏi thừa, từ chối, lỗi kỹ thuật, độ đúng hành vi, chi phí và độ trễ. Bootstrap 2.000 lần theo họ câu với mẫu lấy lại chung; nêu rõ hạn chế của 9 họ. Báo riêng cặp đối lập và phương sai qua seed.
- **N10.** Tái tạo bảng từ log trên môi trường sạch, kiểm demo với ca ngẫu nhiên và đối chiếu đường dẫn đến từng ô. Giữ faithfulness ở trạng thái chưa đo nếu chưa có phép hoán đổi. Bàn giao bảng kết quả, biên bản tái lập và giới hạn.

## 3. Ví dụ cho bước phân rã câu hỏi

Ví dụ giả lập ngoài Test dùng câu “Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?”

| Bước | Đầu vào | Kết quả cần kiểm |
|---|---|---|
| Q1 | Tra doanh thu thuần AAA, quý 3/2024 | 1.500 tỷ đồng, có nguồn |
| Q2 | Tra lợi nhuận gộp AAA, cùng quý | 450 tỷ đồng, có nguồn |
| Q3 | Lấy Q1 trừ Q2 | Giá vốn 1.050 tỷ đồng |
| Q4 | Chia Q2 cho Q3 sau khi kiểm mẫu số | 0,428571… dạng tỷ lệ, hiển thị 42,86% |

Nếu Q1 dùng sai kỳ, Lanh kiểm khâu hiểu câu. Nếu Q1 chọn đúng kỳ nhưng sai phiên bản nguồn, Chi rà bản công bố. Nếu Q1 và Q2 đúng mà Q3 sai, Cúc kiểm bộ thực thi. Nếu Q4 đúng mà điểm sai, Hiền và Linh kiểm nhãn, đơn vị và bộ chấm.

## 4. Các mốc quyết định

| Mốc | Người chốt | Điều kiện chuyển bước |
|---|---|---|
| Cuối N2 | Cả nhóm | Thống nhất chính sách nguồn, định dạng truy vấn con, quy tắc điểm, ngân sách chạy và mục tiêu Dev. |
| Cuối N4 | Chi và Hiền | Các ca có thể đối chiếu đều có bằng chứng. Ca chưa xác minh được đánh dấu riêng. Có 27 câu Dev và lời giải mẫu. |
| Cuối N6 | Cúc và Lanh | Công bố tỷ lệ biểu đạt được trên toàn bộ Dev. Với phần đã hỗ trợ, kế hoạch chuẩn cho đúng kết quả và truy vết đủ nguồn. |
| Cuối N7 | Hiền và Linh | Chỉ chạy trên tập giữ riêng khi cấu hình đã khóa, 36 nhãn được rà và chạy thử tái lập thành công. Nếu chưa đạt, tiếp tục sửa trên Dev. |
| N8–N10 | Cả nhóm | Chạy, chấm, kiểm độc lập, cập nhật báo cáo. Ghi cả trường hợp mô hình mới kém hơn. |

**Ngưỡng đề xuất cho Dev trước khi mở tập mới.** Trên 27 câu bổ sung, đặt mục tiêu đúng hành vi ít nhất 19/27 và tối đa 2/27 sai âm thầm với seed 11 sau sửa. So thêm với C2.1 trên cùng 27 câu và kiểm độ đúng trên 38 câu cũ. Nếu giảm độ đúng hoặc tăng sai âm thầm trên bộ cũ, rà nguyên nhân trước khi khóa. Không loại câu khó khỏi mẫu số để đạt ngưỡng. Độ đúng câu có đáp án số cần báo riêng để tránh cải thiện biểu kiến bằng cách hỏi lại nhiều hơn.

**Ngân sách chạy.** So C2.1 và C2.2 trên 36 câu, 3 seed, 2 chế độ cần 432 lượt. Chạy thêm B0 một lần cho mỗi câu đưa tổng lên 468. Lanh dùng log Dev đo thời gian trung bình mỗi chế độ trước khi chốt lịch N8. Nếu thiếu thời gian, chốt trước một seed cho cả hai bản và ghi rõ hạn chế. Khi chưa có đối chứng cùng điều kiện, kết quả trên 36 câu chỉ mô tả bộ này.

## 5. Cách xác định bản mới có tốt hơn

Linh lập một bảng cho từng tập, tách lần đầu và sau sửa. Mỗi dòng ghi phiên bản, seed, số câu, số đúng hoàn toàn, số sai âm thầm, số hỏi lại đúng, số từ chối, số lỗi thực thi, số lần gọi mô hình và thời gian chạy. Hiền đối chiếu từng câu giữa C2.1 và C2.2, ghi số câu từ sai thành đúng và từ đúng thành sai.

| Tình huống trên Dev | Quyết định đề xuất trước khi chạy mù |
|---|---|
| Truy vấn chuẩn vẫn sai | Chi và Cúc kiểm đầu vào, phép tính và phiên bản báo cáo. Hiền và Linh kiểm đáp án độc lập. |
| Truy vấn chuẩn đúng nhưng mô hình chọn sai bước | Lanh so kế hoạch sinh ra với lời giải mẫu, ghi bước sai đầu tiên rồi kiểm lại trên cả 9 họ. |
| Đúng hành vi tăng nhưng số câu trả đúng số không tăng | Chưa kết luận cải thiện khả năng tính toán. Kiểm nhóm hỏi lại và từ chối trước khi khóa. |
| Đạt ngưỡng hành vi, số câu đúng hoàn toàn trên nhóm có đáp án số tăng so với C2.1 và số sai âm thầm không tăng | Hiền và Linh kiểm điều kiện N7, ghi quyết định và khóa phiên bản. |

Trên tập giữ riêng, báo cáo cả số đếm và tỷ lệ. Ba seed trên 36 câu vẫn chỉ đại diện cho 36 câu khác nhau. Nếu kết quả chưa đủ rõ, ghi giới hạn và giữ nguyên báo cáo. Mọi thay đổi sau khi mở điểm cần được đánh giá tiếp bằng dữ liệu mới.

## 6. Hồ sơ dùng chung

- Trên `main` có [kế hoạch dự án](../../kehoach.md) và [slide 12 về kết quả GĐ3](../../slide-15-trang-bao-cao-tien-do.md#slide-12).
- Các thử nghiệm sau GĐ3 nằm trên nhánh `test`. Xem [hậu kiểm v2](https://github.com/dlxik/NLP-AI-financial-data-assistant/blob/7e120d06edcae51009bbaef97f818fdba68847a7/docs/qa/phase4-posthoc-v2.md) và [manifest Snapshot](https://github.com/dlxik/NLP-AI-financial-data-assistant/blob/7e120d06edcae51009bbaef97f818fdba68847a7/data/reference/snapshot_v2.0_manifest.json).
- Chỉ lưu công khai thống kê tổng hợp, mã và ví dụ giả lập. Câu giữ riêng, Gold, PDF hạn chế chia sẻ và log chi tiết nằm trong kho nội bộ.
