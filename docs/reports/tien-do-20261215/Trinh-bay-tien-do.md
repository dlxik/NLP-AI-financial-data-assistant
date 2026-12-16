# Nội dung trình chiếu báo cáo tiến độ ngày 15/12/2026

## Slide 01 · Trợ lý hỏi đáp dữ liệu tài chính bằng tiếng Việt

*Báo cáo tiến độ • 15/12/2026*

- Nhóm kiểm tra điều gì xảy ra khi AI phải tự chọn dữ liệu, kỳ báo cáo và phép tính để trả lời một câu hỏi tài chính.
- B0 · A · B · C   /   42 câu Test   /   798 lượt chạy

## Slide 02 · Từ 10% lên 12% là tăng bao nhiêu?

*Một câu hỏi, hai cách hiểu*

- 2 điểm phần trăm — Lấy 12% trừ 10%.
- 20% — Lấy phần tăng chia cho mức ban đầu.
- Một trợ lý đáng tin phải nêu cách hiểu hoặc hỏi lại. Số liệu minh họa.

## Slide 03 · Hai hướng sản phẩm trên thị trường

*Điểm xuất phát của đề tài*

- FiinTrade giúp xem chỉ số của doanh nghiệp và so sánh với ngành.
- AlphaSense tổng hợp câu trả lời từ tài liệu và dẫn người đọc về nguồn.
- Nhóm đi sâu vào phép tính sau câu hỏi tiếng Việt: chọn ô nào, dùng kỳ nào, sai ở bước nào.

Nguồn tham khảo: [FiinTrade – Phân tích tài chính](https://web.fiintrade.vn/nhom-trang-tinh-nang/phan-tich-co-ban/phan-tich-tai-chinh/) · [AlphaSense – Generative Search](https://help.alpha-sense.com/hc/en-us/articles/41666587181203-Interacting-with-Generative-Search)

## Slide 04 · Ba đóng góp của nhóm

*Phạm vi nghiên cứu*

- Quy ước tài chính Việt Nam — Tách cổ đông mẹ và toàn tập đoàn, số quý và số lũy kế, doanh nghiệp và ngân hàng.
- Đối chứng kiến trúc — Chạy bốn cách trả lời trên cùng câu hỏi và dữ liệu.
- Kiểm chứng từng bước — Nối ô nguồn, phép tính, đầu ra và đáp án chuẩn; đo cả sai âm thầm.

## Slide 05 · Dữ liệu dùng chung

*Snapshot v1.0*

- 26 mã đủ điều kiện trong danh mục VN30, gồm 15 doanh nghiệp phi tài chính và 11 ngân hàng.
- 9.582 dòng số liệu dạng dài; 858 dòng dạng rộng cho nhánh xử lý bảng.
- 95/100 mẫu kiểm khớp cặp PDF đối chiếu ban đầu. Nhóm giữ bản dữ liệu và ghi rõ 5 ngoại lệ.

## Slide 06 · Bốn cách xử lý cùng một câu hỏi

*Thiết kế đối chứng*

- B0 — Quy tắc nhận diện câu → bộ thực thi.
- A   — Mô hình viết mã Pandas để lọc và tính trên bảng.
- B   — Mô hình viết mã gọi thư viện chỉ tiêu tài chính.
- C   — Mô hình chọn truy vấn JSON → bộ thực thi giới hạn.

## Slide 07 · Cách giữ độc lập cho phép thử

*GĐ1 → GĐ3*

- 30 câu pilot để thống nhất quy ước. 38 câu Dev để phát triển.
- 42 câu Test thuộc 9 họ được niêm phong cùng đáp án chuẩn.
- B0 chạy một lượt. A/B/C chạy 3 seed × 2 chế độ. Tổng cộng 798 lượt.
- Score v1.2 chấm trên log cũ; Bootstrap 2.000 lần theo họ câu.

## Slide 08 · Cả bốn phương pháp đạt 0% đúng trên Test

*42 câu ghép • scorer v1.2*

- Tỷ lệ trả lời lần đầu: B0 14,3%   ·   A 23,8%   ·   B 0%   ·   C 14,3%.
- Tỷ lệ trả lời sau sửa: A 95,2%   ·   B 2,4%   ·   C 14,3%.
- Tổng cộng 426 lượt có mã lỗi và 372 lượt có đầu ra. Không đầu ra nào khớp đầy đủ Gold.

## Slide 09 · Sửa được lỗi chạy vẫn có thể trả lời sai

*Hai kết quả cần đọc cùng nhau*

- A tăng từ 10 lên 40 câu trả lời trên 42 câu mỗi seed. Cả 40 câu sau sửa đều sai theo bộ chấm.
- C giảm từ 108 lỗi truy vấn xuống 0 trên 126 lượt sau sửa. Hệ thống vẫn có thể trả trạng thái ngoài phạm vi.
- Vì vậy nhóm công bố riêng tỷ lệ trả lời, tỷ lệ sai âm thầm và độ đúng.

## Slide 10 · Đổi phiên bản nguồn có thể đổi kết quả

*16 lượt lỗi được rà độc lập*

- 14/14 phép tính số học khớp Gold khi tính từ các ô nguồn niêm phong.
- Với cùng công thức trên Snapshot: 6 khớp, 7 lệch ngoài dung sai, 1 thiếu ô.
- Một lý do là báo cáo kiểm toán có thể trình bày lại số năm trước. Người đọc cần biết phiên bản nào đã được dùng.

## Slide 11 · Ngôn ngữ truy vấn còn thiếu gì?

*Kết quả chẩn đoán mục 6.5*

- 14 truy vấn số học chuẩn trong mẫu nằm ngoài danh mục mà C biểu đạt được.
- 2 ca còn lại hỏi đúng hai lựa chọn ROE, nhưng đầu ra thiếu mã doanh nghiệp và kỳ.
- Mẫu này giúp tìm cơ chế lỗi. Tỷ lệ trong mẫu chưa đại diện cho toàn bộ Test.

## Slide 12 · Trạng thái và bước tiếp theo

*Đề nghị thầy góp ý*

- GĐ3 đã mở bảng điểm, còn ký nghiệm thu. Faithfulness ghi N/A vì chưa thử hoán đổi giá trị.
- GĐ4 sẽ minh họa từng cơ chế lỗi và đối chiếu với nguồn, công thức, kỳ trong một ví dụ xuyên suốt.
- Ưu tiên nghiên cứu tiếp: mở rộng phép ghép có kiểm soát hay đồng nhất phiên bản nguồn trước?
