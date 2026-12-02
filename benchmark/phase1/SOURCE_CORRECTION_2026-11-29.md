# Đính chính nguồn HPG — 29/11/2026

Trợ lý mở lại ảnh render trang PDF 6 của HPG_2024Q4.pdf (hash giữ nguyên theo manifest).
Dòng 10, cột lũy kế năm 2024 hiển thị **138.855.112.131.387 VND**.
Bản chép cũ **138.855.112.131.887 VND** cao hơn 500 VND. Nghi vấn trong báo cáo
origin/linh tại 279ffa5 được xác nhận bằng đọc lại ảnh bởi trợ lý, không phải chữ ký TV5.

Đã sửa ô gốc trong build.mjs và bản chép kiểm toán audit.mjs; tái tạo source_cells,
pilot_gold, PILOT_VA_GOLD, assistant_audit và export evaluation. P07/P10/P20/P30
phụ thuộc ô này. Validator nội bộ và audit đạt sau sửa; điều đó không chứng minh
mọi ô nguồn đã được người thứ hai kiểm tra. Thông báo 'No numeric corrections' của
script audit là so hai bản đã sửa, không có nghĩa lịch sử không từng sửa lỗi.

HIEN_APPROVAL.md giữ làm lịch sử cho phiên bản trước. Chưa ghi nhận Hiền/TV5 tự
đọc và tính lại bản đính chính. Không sửa các trường xác nhận người thật thành true.
