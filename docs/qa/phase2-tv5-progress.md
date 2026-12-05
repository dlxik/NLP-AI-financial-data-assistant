# TV5 — tiến độ QA GĐ2 (05/12/2026)

## Đã hoàn thành khi chưa có gói dữ liệu riêng

- Bộ chấm v1.1 thêm báo cáo `overall` và `by_family`, giữ câu không có dự đoán trong mẫu số, gom câu thiếu nhãn vào `__unlabeled__`, từ chối Gold trùng `question_id`. Dùng `python scripts/score_results.py --gold ... --pred ... --by-family`.
- Công cụ `scripts/select_tv5_audit_sample.py` đã sẵn sàng: kiểm SHA-256 và số dòng theo manifest, chọn đúng 100 `fact_id` bằng seed cố định, kiểm đủ quota ngành/BS-IS-CF/kỳ/phiên bản/nguồn gốc giá trị, không tự bỏ dòng thiếu `source_ref`. Tệp chọn mẫu chỉ được ghi dưới `runs/` (Git ignore), có nhãn `not_reviewed_against_issuer_pdfs`. Unit test dùng dữ liệu giả xác nhận tính tái lập, quota và kiểm hash. Khi nhận CSV của Chi, chạy `python scripts/select_tv5_audit_sample.py` rồi mới bắt đầu mở PDF và ghi kết quả kiểm toán vào biểu mẫu.
- Unit test chấm batch 100 câu giả lập: 100 Gold, 80 dự đoán, 4 họ (25 câu/họ), không mất 20 câu thiếu. Đã nạp thử 58 Gold Dev công khai của TV4; toàn bộ 58 câu được tính vào 22 họ. Đây là kiểm tra công cụ, **không phải** điểm hiệu năng của hệ thống hay điểm Test.
- Trước bản vá TV3, file giả ngoài `allowed_read_dirs` bị đọc qua `pd.io.common.os`; bằng chứng cũ là chuỗi `TV5_SYNTHETIC_SENTINEL` xuất hiện trong kết quả. Sau khi merge commit `12341d1` của Lành vào `linh`, hai ca bảo mật ban đầu **2/2 pass**, không còn `xfail`; bộ test TV3 `tests/pipelines/test_sandbox_v1.py` **7/7 pass**. TV5 bổ sung hai ca giữ chức năng hợp lệ vào chính suite nghiệm thu; chạy lại `pytest -v tests/pipelines/test_sandbox_tv5_security.py` cho **2 pass, 2 fail**. Các con số này chỉ xác nhận những ca đã thử, không chứng minh mọi đường thoát đã bị đóng.

## Lỗi cần TV3 xử lý

**TV5-SEC-01 — đường đọc file đã được chặn trong ca hồi quy:** TV3 thêm guard AST, khóa `os.open` và audit hook runtime. Ca đọc file giả ngoài vùng cho phép giờ trả `security_violation`. Chưa coi đây là chứng nhận an toàn tổng quát; TV5 chưa thử hết các đường ghi file/thực thi lệnh.

**TV5-REG-02 — bản vá làm hỏng thao tác hợp lệ:** chạy `pytest -q tests/pipelines tests/evaluation -rx` cho **3 ca fail**: `test_sandbox_executes_valid_pandas_computation`, `test_sandbox_allows_reading_inside_allowed_dir`, `test_pilot_runner_batch_stability_and_sandbox`. Hai ca đầu trả `security_violation` với thông báo `Operation 'sys._getframe' is disabled in sandbox` khi Pandas thực hiện phép tính/đọc CSV hợp lệ; ca batch chỉ còn 12/15 lượt hợp lệ. Hai regression test TV5 mới tái hiện riêng cả hai lỗi trong suite nghiệm thu. Audit hook đang chặn hoạt động nội bộ cần thiết của thư viện. TV3 cần điều chỉnh để vừa chặn đọc file ngoài allowlist vừa giữ hai ca hợp lệ, sau đó TV5 chạy lại cả bộ security và pipeline. Không gỡ guard chỉ để làm test xanh nếu đường thoát cũ mở lại.

## Chưa thể xác nhận

- Chưa có CSV Snapshot v1.0 và bộ PDF nhà phát hành gốc ở workspace. Manifest Git có hash và thống kê nhưng không có 9.582 giá trị. Vì vậy chưa rút/chấm 100 mẫu phân tầng; không điền kết quả hay tỷ lệ lỗi giả. Quy trình/quota và biểu mẫu đã có tại `docs/qa/audit-100-sampling-protocol.md` và `evaluation/templates/audit_100_template.csv`.
- 42 câu Test/Gold và phiếu 25 câu của TV4 là gói riêng bị Git ignore, chưa được bàn giao tại workspace. Vì vậy chưa thể gán nhãn độc lập, tính Cohen's kappa, rà ranh giới họ Test–Dev hoặc niêm phong Gold. Không dùng Gold đã xem để giả làm đánh giá độc lập.
- Scorer v1.1 đã sẵn sàng chấm batch >=100 và phân tích theo họ khi có dự đoán/Gold. Chưa có batch 100 dự đoán thực để công bố kết quả.

**Kết luận cổng GĐ2:** chưa nghiệm thu. Đường TV5-SEC-01 đã bị chặn trong test, nhưng TV3 cần sửa TV5-REG-02 và qua lại test đầy đủ; TV1 bàn giao Snapshot cùng PDF nguồn để TV5 đối chiếu 100 mẫu; TV4 bàn giao kín phiếu Test để TV5 gán nhãn và tính kappa. Chỉ sau đó nhóm mới khóa Snapshot/niêm phong Test theo `kehoach.md`.
