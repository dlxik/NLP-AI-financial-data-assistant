# Phiếu đối chiếu độc lập của Linh (TV5)

Ngày lập phiếu 03/12/2026. **Trạng thái chờ Linh đối chiếu**. Mẫu gồm 5 câu trong bộ 30 câu pilot công khai. Seed ngẫu nhiên là `6dbd2026aafafcc5ccdac1ad86d6cd38`. Để tái lập, tính SHA-256 trên chuỗi UTF-8 `<seed>/<ID>` cho P01–P30, sắp tăng dần theo chuỗi hex, lấy 5 ID đầu theo thứ tự dưới đây.

Linh đọc nguyên văn câu trong `pilot_questions.json`, lấy PDF đúng phiên bản theo `sources/manifest.json`, rồi ghi trang, dòng, cột, đơn vị và phép tính. Với câu mơ hồ, ghi cách xử lý và lý do. Sau khi ghi kết quả riêng mới mở Gold để so sánh.

| ID | Báo cáo để tra | Ô nguồn và đơn vị Linh đã đọc | Phép tính hoặc hành động của Linh | Khớp Gold? |
|---|---|---|---|---|
| P19 | TCB quý IV/2024 | | | |
| P29 | VCB năm 2024 và TCB quý IV/2024 | | | |
| P12 | MWG quý IV/2024 | | | |
| P21 | FPT quý IV/2024 | | | |
| P10 | HPG quý IV/2024 | | | |

Người thực hiện và ngày hoàn thành: __________

Linh ghi kết quả vào đúng 5 mục trong `review_register.json` và lưu chênh lệch phát hiện được. Điều kiện nghiệm thu mẫu là cả 5 câu khớp với phiên bản Gold đã duyệt.
