# TV4 xác nhận hồ sơ GĐ3 ngày 13/12/2026

TV4 xác nhận dùng session experiment-001 và chấm lại từ log niêm phong sau khi Lanh, Cúc, Linh và Hiền ghi nhận quy ước chung. Session được chạy từ mã tại commit `59f2a3a`. Commit QA `e9db640` bổ sung hồ sơ và fixture tổng hợp sau phiên chạy.

TV4 đã khởi động lại đúng container `hien-phase3-blind-1212` để chạy `python scripts/freeze_tv2.py --check` bằng script của commit phiên Test. Thư mục làm việc tạm tham chiếu đến `/app/src`, `/app/configs` và bản sao artifact tại `/output/freeze-check`. Kết quả đạt, mã thoát 0. SHA-256 tính trong container khớp manifest đã duyệt.

| Artifact | SHA-256 |
|---|---|
| B0 | `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd` |
| C | `437fb8c1544681aac3bec3e326594747fa07f37fee2b67b869a46630f7b2eb6b` |
| Gói session đã bàn giao | `d3ea5d4a43157a7ba5143beb410cf78880f09eb95a83e7d34504eae0622fd61a` |

## Phạm vi và lịch đề xuất của TV4

Ngày 13/12/2026, Hiền chuyển xác nhận của nhóm cho phương án và lịch tương đối bên dưới. Nhóm dùng session hiện có, cắt D rồi B1, thống nhất quy ước chấm trên fixture và giao Linh chấm lại từ log. Ngày T được xác định khi Linh có bảng điểm chính thức và Bootstrap.

TV4 chọn cắt hai thí nghiệm phụ theo thứ tự D rồi B1 của Mục 9 để dành thời gian cho chấm, Bootstrap và chẩn đoán bốn hệ thống chính. Đây là phương án phía Hiền đưa ra để nhóm ghi vào biên bản cổng.

- **Trước khi khóa bảng điểm** — Bốn bên dùng fixture tổng hợp của TV3 để chốt cách so metric, answer_type, kỳ, đơn vị và cảnh báo. Linh lưu phiên bản bộ chấm, hash đầu vào và lý do thay đổi so với lần chấm đầu.
- **Ngày T** — T là ngày Linh xác nhận bảng điểm chính thức và Bootstrap đã sẵn sàng. Đề xuất họp nội bộ lúc 17:00 giờ Việt Nam ngày T để nhóm quyết định mở niêm phong. Linh trình kết quả first_pass và repair riêng.
- **T+1** — Hiền và Linh lập sổ ca lỗi mục 6.5, ghi tiêu chí chọn, tham chiếu log và hash. Người gán nhãn lập truy vấn chuẩn, ghi nguồn và đáp án độc lập. Người thứ hai rà trước khi chạy chẩn đoán.
- **T+2** — Cúc phối hợp chạy truy vấn đã rà trên bộ thực thi và Snapshot khóa trong môi trường riêng. Linh đối chiếu với đáp án để phân loại lỗi hiểu câu, lỗi thực thi/dữ liệu và ca chưa phân định. Tổ chức cổng GĐ3 khi đủ bảng kết quả và biên bản chẩn đoán. Các mốc T+1 và T+2 là lịch đề xuất, phụ thuộc việc hoàn tất rà độc lập.

## Quyết định của nhóm ngày 15/12/2026

Theo xác nhận của Hiền, nhóm thống nhất ghi **faithfulness = N/A (chưa đánh giá)** vì chưa thực hiện phép thử hoán đổi giá trị giữa hai thực thể. Nhóm chấp nhận ghi giới hạn này khi nghiệm thu GĐ3.

Linh xác nhận đã chạy lại scorer v1.2 trên log niêm phong và thu được cùng SHA-256 cho bảng điểm. Bootstrap 2.000 lần trên 9 họ câu và thống kê theo seed đã sẵn sàng. Hiền và Linh đã đối chiếu, chốt sổ chẩn đoán mục 6.5 cho 16 ca mẫu.

Hồ sơ đã sẵn sàng để nhóm mở niêm phong bảng điểm và ký biên bản nghiệm thu.

Ngày 15/12/2026, theo yêu cầu của Hiền, TV4 đã mở bảng điểm v1.2 trong phạm vi nội bộ. TV4 tái lập báo cáo từ log đã khóa bằng scorer của Linh tại commit `f0aab58`. SHA-256 của tệp kết quả khớp bản cuối Linh bàn giao: `31018a17b1819c8c14991f4cad75de2c54016a86bf729c5ebcdb8c70e6392890`. Tệp nội bộ nằm tại `runs/phase3/experiment-001/tv5-score-v1.2-final.json`. Việc ký biên bản nghiệm thu của nhóm đang chờ xác nhận.
