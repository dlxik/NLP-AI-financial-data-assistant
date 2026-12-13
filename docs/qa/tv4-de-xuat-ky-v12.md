# Ý kiến TV4 về kỳ, metric và candidates cho scorer v1.2

Ngày 14/12/2026, TV4 xác nhận các quy ước dưới đây để TV5 dẫn khi khóa mapping. Phiếu ghi quyết định phía TV4. Lanh và Linh còn cần xác nhận ngoại lệ ROE và cách chuẩn hóa candidates trước khi Cúc cập nhật dòng TV2.

**Kỳ và đơn vị.** TV4 chọn `FY2024` cho các họ ghép theo năm tài chính, kể cả chênh lệch ROE/ROA. Khi Gold dùng công thức nhân 100 để biểu diễn điểm phần trăm, tầng chuyển Gold chia cả `value` và `abs_tol` cho 100, giữ `rel_tol` và dùng đơn vị `pp`. Theo kiểm của TV5, quy tắc này áp dụng cho 15 Gold. GĐ3 giữ token `bank_interest_income`. TV5 xác nhận không cần bổ sung ứng viên ngân hàng hoặc cảnh báo bắt buộc. Hai số đếm điều kiện (b) đều bằng 0 nên bỏ phân tích độ nhạy đó.

**Metric.** TV5 liệt kê từng họ trong mapping riêng. Tám họ tính đại lượng ghép ngoài danh mục dùng metric Gold `null`. TV4 cũng chọn `null` cho họ thứ chín khi chính cơ sở mẹ/tổng của ROE cần được làm rõ. Mọi phương pháp phải trả metric là chuỗi có nội dung sau khi bỏ khoảng trắng và khác sentinel `unresolved`. Các điều kiện về status và answer_type vẫn áp dụng.

**Hai cách hỏi lại về cơ sở ROE.** Gold chuyển đổi yêu cầu tập `{roe_ttm, roe_total}`. TV4 đồng ý cho TV5 khai triển token output `roe_basis` thành hai lựa chọn này trước phép kiểm tập con, chỉ khi Gold yêu cầu làm rõ xung đột phạm vi sở hữu ROE. Áp dụng như nhau cho B0/A/B/C. Prompt C đã khóa cho phép cả hai cách diễn đạt. Việc khai triển candidates không thay đổi metric hoặc kỳ của output.

| Fixture giả với status và answer_type đúng | Kỳ vọng |
|---|---|
| Metric có nội dung, candidates chứa cả hai cơ sở | Đạt kiểm tra metric và candidates |
| Metric có nội dung, candidates gồm period và roe_basis | Đạt hai kiểm tra trên |
| Metric có nội dung, candidates chỉ có period hoặc chỉ có một cơ sở | Thiếu lựa chọn |
| Metric unresolved, candidates đủ hai cơ sở | Sai metric |

**Đính chính căn cứ.** Nhánh hỏi ROE thiếu thông tin dùng `ROE_CLARIFY_METRIC`; Dev D213 hỏi lại kỳ. Hai căn cứ này đã được viện dẫn nhầm trong phiếu cũ. Khi câu đồng thời nêu hai cơ sở, parser xử lý theo nhánh ROE mơ hồ. TV2 ghi nhận trên fixture của bản khóa rằng B0 trả metric `unresolved`, kỳ null và hai lựa chọn cơ sở. Căn cứ cho quy tắc candidates là từ vựng và prompt của bản khóa. [Parser B0](../../src/fin_assistant/b0/parser.py) · [Prompt C](../../src/fin_assistant/method_c/prompt.py)
