# TV5 — tiến độ QA GĐ2 (05/12/2026)

## Đã hoàn thành khi chưa có gói dữ liệu riêng

- Bộ chấm v1.1 thêm báo cáo `overall` và `by_family`, giữ câu không có dự đoán trong mẫu số, gom câu thiếu nhãn vào `__unlabeled__`, từ chối Gold trùng `question_id`. Dùng `python scripts/score_results.py --gold ... --pred ... --by-family`.
- Công cụ `scripts/select_tv5_audit_sample.py` đã sẵn sàng: kiểm SHA-256 và số dòng theo manifest, chọn đúng 100 `fact_id` bằng seed cố định, kiểm đủ quota ngành/BS-IS-CF/kỳ/phiên bản/nguồn gốc giá trị, không tự bỏ dòng thiếu `source_ref`. Tệp chọn mẫu chỉ được ghi dưới `runs/` (Git ignore), có nhãn `not_reviewed_against_issuer_pdfs`. Unit test dùng dữ liệu giả xác nhận tính tái lập, quota và kiểm hash. Khi nhận CSV của Chi, chạy `python scripts/select_tv5_audit_sample.py` rồi mới bắt đầu mở PDF và ghi kết quả kiểm toán vào biểu mẫu.
- Unit test chấm batch 100 câu giả lập: 100 Gold, 80 dự đoán, 4 họ (25 câu/họ), không mất 20 câu thiếu. Đã nạp thử 58 Gold Dev công khai của TV4; toàn bộ 58 câu được tính vào 22 họ. Đây là kiểm tra công cụ, **không phải** điểm hiệu năng của hệ thống hay điểm Test.
- Kiểm thử độc lập Sandbox v1.0 bằng file giả: 3/3 đường trực tiếp (`import os`, `open`, `pd.read_pickle`) bị chặn; 1/1 đường đi qua đối tượng `pd.io.common.os` **không bị chặn**. Mã trong sandbox gọi `os.open`/`os.read` và trả về chính xác chuỗi `TV5_SYNTHETIC_SENTINEL` từ file nằm ngoài `allowed_read_dirs`. Regression test `test_pandas_os_cannot_read_outside_allowlist` được đánh dấu `xfail` để bộ test vẫn chạy, nhưng cổng bảo mật GĐ2 **chưa đạt**. Chạy `pytest ... --runxfail` sẽ thấy ca này thất bại cho tới khi sửa.

## Lỗi cần TV3 xử lý

**TV5-SEC-01 — nghiêm trọng:** guard AST chỉ chặn import/call trực tiếp; `pandas` được tiêm vào sandbox để lộ module `os` qua `pd.io.common.os`. Quy tắc `allowed_read_dirs` hiện chỉ được áp vào `builtins.open`/`io.open`, không áp vào `os.open`. TV3 cần chặn đường truy cập đối tượng và cân nhắc cách ly ở mức tiến trình/hệ điều hành; không nên coi blocklist AST là ranh giới bảo mật duy nhất. Sau khi sửa, chạy lại toàn bộ `tests/pipelines/test_sandbox_tv5_security.py` và bỏ `xfail` khi test an toàn thực sự pass. TV5 chỉ kiểm chứng đọc file giả; chưa kiểm thử ghi file hoặc thực thi lệnh qua đường này.

## Chưa thể xác nhận

- Chưa có CSV Snapshot v1.0 và bộ PDF nhà phát hành gốc ở workspace. Manifest Git có hash và thống kê nhưng không có 9.582 giá trị. Vì vậy chưa rút/chấm 100 mẫu phân tầng; không điền kết quả hay tỷ lệ lỗi giả. Quy trình/quota và biểu mẫu đã có tại `docs/qa/audit-100-sampling-protocol.md` và `evaluation/templates/audit_100_template.csv`.
- 42 câu Test/Gold và phiếu 25 câu của TV4 là gói riêng bị Git ignore, chưa được bàn giao tại workspace. Vì vậy chưa thể gán nhãn độc lập, tính Cohen's kappa, rà ranh giới họ Test–Dev hoặc niêm phong Gold. Không dùng Gold đã xem để giả làm đánh giá độc lập.
- Scorer v1.1 đã sẵn sàng chấm batch >=100 và phân tích theo họ khi có dự đoán/Gold. Chưa có batch 100 dự đoán thực để công bố kết quả.

**Kết luận cổng GĐ2:** chưa nghiệm thu. Cần TV3 vá TV5-SEC-01 và qua lại test; TV1 bàn giao Snapshot cùng PDF nguồn để TV5 đối chiếu 100 mẫu; TV4 bàn giao kín phiếu Test để TV5 gán nhãn và tính kappa. Chỉ sau đó nhóm mới khóa Snapshot/niêm phong Test theo `kehoach.md`.
