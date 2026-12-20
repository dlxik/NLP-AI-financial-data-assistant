# TV4 · Bàn giao đợt cải thiện GĐ4

Ngày 18/12/2026 · Nhánh `hien` · [Kế hoạch và tiêu chí](ke-hoach-cai-thien-gd4.md)

**Trạng thái** — Đã lập sổ hậu kiểm, dựng bộ Dev và chuẩn bị bản nháp để TV5 rà độc lập. Chưa khóa tập mới, chưa chạy mù và chưa có điểm C2.2. Không dùng báo cáo này để thay bảng điểm chính thức GĐ3.

## 1. Vì sao sửa nhãn kỳ chưa đủ?

Đã kiểm tra 798 mã lượt với kế hoạch của phiên hậu kiểm C2.0 trên Snapshot v2.0. Có 42 câu, mỗi câu có 19 lượt gồm B0 một lần và A/B/C mỗi phương pháp hai chế độ, ba seed. Báo cáo `score-final.json` có SHA-256 `11279d09313716299431f2bcd7cb50603c9d4beded3d72aeb269a15ba2f8ea96`.

| Phương pháp | Chế độ | Lượt | Có trả lời | Đúng hoàn toàn (A−W)/N | Đúng hành vi |
|---|---|---:|---:|---:|---:|
| B0 | Lần đầu | 42 | 14,3% | 0% | 4,8% |
| A | Lần đầu | 126 | 33,3% | 0% | 0% |
| A | Sau sửa | 126 | 92,9% | 0% | 2,4% |
| B | Lần đầu | 126 | 2,4% | 0% | 0% |
| B | Sau sửa | 126 | 0,8% | 0% | 0% |
| C2.0 | Lần đầu | 126 | 19,8% | 0% | 0% |
| C2.0 | Sau sửa | 126 | 18,3% | 0% | 0% |

Bộ chấm tính cả bảng rỗng hợp lệ vào lượt trả lời. Trong phiên này mọi lượt được tính là trả lời đều sai. Tăng tỷ lệ trả lời riêng lẻ có thể làm tăng số câu sai âm thầm.

| Đối chiếu độc lập với điểm mô hình | Kết quả | Việc tiếp theo |
|---|---|---|
| Lắp số từ Snapshot vào công thức cũ | 11 khớp dung sai, 25 lệch, 4 thiếu đầu vào, 2 hỏi lại | Giữ nguyên Gold cũ. Kiểm phiên bản nguồn trước khi kết luận dữ liệu sai. |
| Gộp các ô trùng của 40 câu số | 60 ô, gồm 30 khớp, 26 khác và 4 thiếu | Chi nhận danh sách 30 ô cần rà, đối chiếu kỳ, phạm vi, trang, lần công bố và số so sánh. |
| C2.0 sau sửa trên 11 câu khớp | 27/33 ngoài phạm vi, 3/33 hỏi thừa, 3/33 trả số lệch kỳ | Ba lượt trả số thuộc cùng một câu. Nguồn ghi nhận không trùng ô công thức yêu cầu, có cả sai chỉ tiêu. Kiểm từ bước chọn nguồn. |

Sổ riêng lưu công thức, kỳ, chỉ tiêu, nguồn, từng lượt và sai khác quan sát được đầu tiên. Trường `first` kiểm lần lượt lỗi thực thi, trạng thái, mã, kỳ, chỉ tiêu, đơn vị và số. Trường `first_observed` đánh dấu thêm trường hợp C có tham chiếu nhưng không trùng bất cứ ô nguồn nào. Cần xem truy vấn và các phép tương đương trước khi quy nguyên nhân. Không suy diễn ý định nội bộ của mô hình từ đầu ra.

## 2. Dev cho Cúc và Lanh

[27 câu Dev](../../benchmark/dev/phase4/tasks.csv) chia đều 9 họ. Có 23 câu số, 2 câu thiếu dữ liệu, 2 câu cần hỏi lại. Giữ riêng 38 câu Dev cũ để đo hồi quy. Không lấy cột công thức, họ, đơn vị hoặc hành động làm đầu vào mô hình.

| Mã Dev | Năng lực cần thử |
|---|---|
| D401–403 | Loại lợi ích không kiểm soát, tính tăng trưởng và tỷ trọng vốn mẹ |
| D404–406 | Chọn đúng phạm vi lợi nhuận, phân biệt tỷ lệ gộp và trung bình tỷ lệ |
| D407–409 | Tách tài sản và nguồn vốn, xử lý thiếu dòng nợ |
| D410–412 | Tách lợi nhuận không kiểm soát, tính đóng góp và cộng dồn |
| D413–415 | Phân biệt số dư cuối kỳ và bình quân khi tính ROE, ROA |
| D416–418 | So sánh tốc độ tăng trưởng qua các kỳ |
| D419–421 | Tách phần biến động vốn chưa giải thích bởi lợi nhuận |
| D422–424 | Chọn đúng mẫu số khi tính đóng góp của nợ |
| D425–427 | Hỏi lại khi phạm vi mâu thuẫn và tính khi yêu cầu đã rõ |

**Cách đọc công thức.** A là tổng tài sản, L là nợ phải trả, E là tổng vốn chủ, N là lợi ích không kiểm soát trong vốn, T là LNST toàn bộ, P là LNST mẹ. Số 0 chỉ năm ghi trên dòng, 1 và 2 lùi từng năm. Dùng số dư cuối Q4 cho bảng cân đối và số FY cho thu nhập. Ngày hỏi là 18/12/2026. Nếu hai phiên bản cùng ngày, dừng để rà. Không tự điền số thiếu.

Ví dụ D403 cần bốn lượt tra E0, N0, E1, N1. Tính hai tỷ trọng vốn mẹ rồi lấy năm sau trừ năm trước. Nếu tỷ trọng từ 0,72 xuống 0,70 thì giá trị chấm là −0,02 và hiển thị −2 điểm phần trăm. Dung sai đề xuất là 1 VND hoặc 1e−10 dạng phân số, dung sai tương đối bằng 0. Các phép ghép dùng metric Gold null theo quy ước v1.2. TV5 cần xác nhận quy tắc chấm mới trước khi khóa.

**Tái tạo từ thư mục gốc**, dùng Python 3.10 trở lên với Snapshot v2.0 nội bộ khớp manifest.

```powershell
python scripts/build_tv4_phase4.py
python -m pytest -q tests/test_tv4_phase4.py
```

Lệnh dựng ghi đè bản nháp Dev tại `runs/phase4/tv4-v1/dev-v1.1/`. Chỉ truyền `questions.for-runner.json` cho mô hình. Cúc dùng `solutions.json` để tra từng ô, phép tính, giá trị trung gian và đơn vị. Lanh so kế hoạch sinh ra với lời giải mẫu. Linh dùng `gold.json` với scorer hỗ trợ metric null. Khi Snapshot đổi phải tạo đợt mới, kiểm lại ca thiếu dữ liệu và mọi hash.

**Cập nhật TV4 ngày 19/12/2026.** Theo [Output Contract, mục đơn vị](../specs/output-contract.md#L123), D415 và D427 hỏi số lần nên dùng `times` cho thương cuối. ROE và ROA trung gian vẫn là `ratio`. Giữ nguyên công thức, giá trị, dung sai và câu hỏi. Bước cuối trong lời giải ghi cùng đơn vị với Gold, kể cả `pp`. Chờ Cúc và Lanh xác nhận trước khi khóa. Gói rà độc lập 36 câu giữ nguyên.

**Tái tạo sổ cũ** trên máy TV4 có gói keeper v2, bản đối chiếu và phiên hậu kiểm gốc.

```powershell
python scripts/audit_tv4_phase4.py
```

Lệnh ghi vào `runs/phase4/tv4-v1/audit/`. Chỉ chia sẻ `chi.json` với TV1 qua kênh riêng. Sổ đầy đủ và các log chỉ dành cho TV4/TV5.

## 3. Bàn giao riêng và điều kiện trước phiên mới

Các gói nằm trong `runs/phase4/tv4-v1/handoff/` trên máy TV4. Mỗi ZIP có tệp SHA-256 đi kèm. Đã kiểm nội dung và hash bản nháp. Người nhận so hash trước khi dùng.

| Người nhận | Gói | Phản hồi cần có |
|---|---|---|
| Chi | `tv1-source-review.zip` | Quyết định từng ô kèm bằng chứng hoặc lý do chưa xác minh. Gửi hash Snapshot ứng viên nếu thay đổi. |
| Cúc và Lanh | `dev-27-v1.1.zip` | Kết quả kế hoạch chuẩn, kết quả C2.1/C2.2 trên Dev, cấu hình, chi phí và lỗi đầu tiên. |
| Linh | `tv5-review-36.zip` | Điền phiếu độc lập, ghi ô nguồn, PDF, công thức, kết quả, đơn vị và lý do. Gửi lại nhãn gốc trước khi xem lời giải TV4. |

Bản nháp giữ riêng có 36 câu, mỗi họ 4 câu. Có 30 câu số, 3 câu thiếu và 3 câu hỏi lại. Sáu cặp đối lập nằm trong 36 câu. Đã kiểm mỗi cặp cùng mã, kỳ, họ, đơn vị và khác kết quả vượt dung sai. Đã so văn bản sau chuẩn hóa với 30 pilot, 38 Dev thực, 20 Dev giả lập, 27 Dev mới và 42 Test cũ. Đã thử phát hiện công thức tương đương bằng 8 bộ số giả lập thỏa đẳng thức tài sản bằng nợ cộng vốn cho Dev mới, tập giữ riêng và công thức Test cũ. Các kiểm tra này có thể bỏ sót trùng nghĩa. TV5 rà thêm trước khi khóa.

- [ ] Chi xác nhận nguồn. Hiền và Linh đối chiếu hai bản nhãn, ghi bất đồng, giữ nguyên bản đầu. Ghi riêng các ô chưa có PDF đối chiếu.
- [ ] Cúc và Lanh chạy Dev với cùng điều kiện. Mốc đề xuất cho seed 11 sau sửa là đúng hành vi ít nhất 19/27, sai âm thầm tối đa 2/27, số câu đúng hoàn toàn trên nhóm có đáp án số tăng so với C2.1 và không tăng sai âm thầm. Kiểm hồi quy trên 38 câu cũ.
- [ ] Nhóm ký cấu hình, ngân sách, quy tắc chấm. Hiền và Linh khóa hash câu, Gold, Snapshot, mã, scorer và cấu hình sau khi chạy thử tái lập trên Dev. Hash nháp chưa phải chữ ký nghiệm thu.
- [ ] Hiền chạy mù khi đủ điều kiện. Theo phương án ba seed 11/22/33, hai chế độ và hai phiên bản C có 432 lượt, cộng 36 lượt B0 thành 468. Giữ cả phiên lỗi, bàn giao log riêng và kiểm hash với Linh.
- [ ] Linh chấm cùng scorer và bootstrap theo họ. Hiền đối chiếu từng câu đổi từ sai thành đúng và ngược lại, tách sai âm thầm, cặp đối lập, độ trễ và chi phí. Báo riêng Dev, 42 câu hậu kiểm và tập giữ riêng. Không dùng điểm hậu kiểm thay điểm thử nghiệm mới.
