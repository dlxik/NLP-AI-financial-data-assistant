# Rà soát runner và bộ chấm phiên GĐ3

Phạm vi là mã khóa tại commit `59f2a3a`, lịch 798 lượt, log đã thu và Gold chuyển đổi riêng của phiên. Không chạy lại model hoặc sửa mã đóng băng.

## Phát hiện cần nhóm và Linh xử lý

Tất cả 372 output được thu đều bị bộ chấm báo `metric mismatch`. Bảng `metric_by_family` hiện dùng nguyên 9 tên family_id làm tên metric. Theo yêu cầu của Hiền, trợ lý đã chọn quy ước này trước phiên, nhưng không có bằng chứng Lanh hay Linh đã duyệt nó làm danh mục metric trong Output Contract trước khi khóa runner. Bốn tài liệu prompt A/B/C và Output Contract trong phiên không chứa bất kỳ tên nào trong 9 tên đó. Packet runner chỉ chứa question_id, question và question_date. Do đó, tiêu chí so khớp metric hiện nay cần được nhóm rà lại trước khi coi 0/372 là điểm phản ánh năng lực hệ thống.

So sánh bỏ qua riêng lỗi metric cho thấy cả 372 output vẫn có ít nhất một lỗi khác theo scorer hiện hành. Số lỗi theo trường có thể trùng trên cùng một output.

| Method | Output | Lệch status | Lệch answer_type | Lệch metric | Lệch period | Sai value theo tolerance |
|---|---:|---:|---:|---:|---:|---:|
| B0 | 42 | 34 | 37 | 42 | 6 | 6 |
| A | 156 | 72 | 72 | 156 | 39 | 84 |
| B | 30 | 27 | 30 | 30 | 3 | 3 |
| C | 144 | 120 | 120 | 144 | 24 | 24 |

Các số này là kết quả đối chiếu kỹ thuật với Gold chuyển đổi hiện tại, chưa là điểm chính thức. Gold chuyển đổi còn suy `answer_type=single` cho mọi Gold status `ok`, `table` cho `empty_valid`, và `action` cho trạng thái còn lại. Nhóm cần kiểm tra quy ước này và các trường ticker, period, candidates theo từng trường hợp riêng với Linh, tránh tự sửa Gold đã niêm phong.

## Runner và lỗi first_pass

Runner đọc packet theo question_id, truyền question_date và seed từ plan, đặt ngân sách 1 lần gọi cho first_pass và tối đa 3 lần gọi cho repair. Log có đủ 798 job theo custody. Mã điều phối chạy từng job độc lập và checkpoint từng bản ghi.

B first_pass có 126/126 lỗi cuối, gồm 112 runtime_error, 11 json_parse_error và 3 security_violation. C first_pass có 108/126 c_language_error, gồm 25 malformed, 50 period_outside_language và 33 custom_arithmetic. C repair có 18, 105 và 3 lượt lần lượt dùng 1, 2 và 3 lần gọi, tất cả có output. Theo kiểm tra của Lanh và Cúc, các lỗi đã thống kê phù hợp với đầu ra model và khoảng trống giao diện prompt B. Log cuối không ghi timeout, worker exited, memory_limit, cpu_limit hay ModuleNotFoundError. Chưa thể dùng log lỗi cuối để loại trừ mọi lỗi trung gian trong repair.

## Đề xuất quyết định

1. Giữ nguyên phiên và hash gói `d3ea5d4a43157a7ba5143beb410cf78880f09eb95a83e7d34504eae0622fd61a`. Không sửa code đóng băng hoặc chạy lại khi nhóm chưa quyết định.
2. Linh và Lanh cùng Cúc rà Output Contract và bộ chuyển Gold với các ví dụ tổng hợp, xác nhận chính sách metric, answer_type, period và các trạng thái. Ghi rõ các thay đổi chính sách so với bản chấm ban đầu và kiểm tra với fixture, không tối ưu theo dự đoán Test.
3. Nếu nhóm sửa cách chấm, Linh tạo phiên bản chấm mới từ raw log đã niêm phong, lưu hash mapping, Gold chuyển đổi, code và kết quả. Việc này không cần gọi lại model. Nếu phát hiện runner thực sự sai làm thay đổi đầu ra, nhóm họp quyết định sửa, đóng băng build mới và tạo session mới tách biệt.
4. Giữ kết quả riêng, chỉ bàn giao ví dụ có chứa Test cho TV4/TV5 theo phạm vi được phép. Chỉ công bố số liệu khi nhóm thống nhất mở niêm phong.
