# TV2 kiểm C2.2 bằng kế hoạch chuẩn trên 65 câu Dev

Ngày 20/12/2026 · Cúc (TV2) gửi Lanh, Hiền, Linh, Chi · Tìm lỗi trên `main` tại `93511d5`, sửa và chạy lại trên `05a890d` · Không gọi mô hình

## Kết luận

**C2.2 tính đúng cả 65 câu Dev khi nhận kế hoạch chuẩn và số liệu đúng phiên bản mà Gold dùng.** Ở từng câu, C2.2 cũng đọc đúng tập ô nguồn. Không câu Dev nào cần phép toán mà C2.2 chưa có.

**Đã sửa 9 lỗi tìm thấy** (mục 3). Không lỗi nào làm sai đáp án Dev khi dùng kế hoạch chuẩn, nhưng 4 lỗi đơn vị và 2 lỗi mẫu số có thể gây sai âm thầm khi mô hình tự lập kế hoạch. Ba lỗi còn lại làm hỏng truy vết ở bước trung gian.

**Kết quả C2.2 đã chạy với mô hình trước bản sửa này cần chạy lại**, vì đơn vị, quy tắc mẫu số và cách báo lỗi đều thay đổi. Phiên bản bộ thực thi mới là `c-exec-2.2-proto.1`.

**Đã chạy trên toàn Snapshot v2.0** (9.578 dòng, SHA-256 `9e299c28…cc1765e`, khớp gói Dev v1.1):

- **27 câu mới: 27/27 đúng.** Dựng lại gói Dev từ Snapshot cho ba file câu hỏi, Gold và lời giải trùng từng byte với `dev-27-v1.1.zip`.
- **38 câu cũ: 24/38 đúng.** 14 câu lệch do Gold và Snapshot lấy phiên bản báo cáo khác nhau, không phải do phép tính (mục 2).

**Nguồn cho 38 câu cũ:** không nên dùng Snapshot v2.0 để kiểm hồi quy, vì ở đó kế hoạch đúng cũng chỉ khớp Gold 24/38 câu. Hiền đã đề xuất dùng bảng nguồn riêng của Dev 38 ([chi tiết](tv4-dev38-hpg-20261220.md)), chờ Linh xác nhận. C2.2 với kế hoạch chuẩn đúng 38/38 trên cả bảng `legacy` và bảng `pdf-candidate`.

## 1. Kết quả trên Dev

| Tập | Dữ liệu dùng để chạy | Cách viết kế hoạch | Đúng |
|---|---|---|---|
| 38 câu cũ | Bảng nguồn Dev 38, cả bản cũ và bản đính chính của TV4 | Tra thẳng chỉ số | 38/38 |
| 23 câu tỷ số trong 38 câu cũ | Như trên | Ghép từ các ô gốc | 23/23 |
| 27 câu mới | Toàn bộ Snapshot v2.0 | Kế hoạch của Lanh | 27/27 |
| 38 câu cũ | Toàn bộ Snapshot v2.0 | Tra thẳng chỉ số | 24/38 |

Mọi kế hoạch đều qua verifier và mọi kết quả đều hợp lệ theo Output Contract. Cột "Đúng" lấy từ bộ chấm.

- D409 và D424 trả đúng `missing_data`. Snapshot v2.0 không có dòng nợ phải trả nào cho cả 11 ngân hàng, nên hai câu này thật sự thiếu dữ liệu.
- Trên Snapshot, 23 câu tỷ số cũ cho cùng kết quả dù tra thẳng hay ghép từ ô gốc.

## 2. Vì sao 14 câu cũ lệch trên Snapshot

Cả 14 câu đều có ít nhất một ô đầu vào khác giữa bộ Dev và Snapshot.

| Nguyên nhân | Số câu | Câu |
|---|---:|---|
| Gold lấy BCTC quý 4/2024 chưa kiểm toán, Snapshot có bản kiểm toán 2024 | 10 | D2R01, D2R02, D2R03, D2R04, D2R12, D2R13, D2R14, D2R21, D2R22, D2R30 |
| Gold lấy số đầu kỳ 2023 trong báo cáo năm 2024, Snapshot chỉ có bản công bố đầu năm 2024 | 4 | D2R07, D2R09, D2R18, D2R34 |

Kết quả này phù hợp với đề xuất của Hiền: kiểm hồi quy 38 câu trên một bảng nguồn cố định, 27 câu mới dùng Snapshot v2.0, và báo điểm riêng từng tập.

**Ô HPG đã rõ nguyên nhân.** D2R25 lệch 36.000 đồng do bộ Dev chép đảo hai chữ số. Theo [đối chiếu PDF của Hiền](tv4-dev38-hpg-20261220.md), số trong Snapshot khớp với PDF. Hiền còn tìm thấy một ô HPG khác chép sai, ảnh hưởng D2R03 và D2R04; hai câu này lệch Snapshot vì cả lỗi chép lẫn khác phiên bản. Các đính chính này đang chờ Linh xác nhận.

## 3. Chín lỗi đã sửa

| Mã | Trước khi sửa | Sau khi sửa |
|---|---|---|
| U1 | Nợ/vốn năm nay trừ nợ/vốn năm trước, cả hai khai `times`, trả nhãn `pp` | Trả `times` |
| U2 | VND/VND khai `unit="times"` nhưng thiếu `output_unit` thì trả `ratio` | Trả `times` |
| U3 | Verifier bỏ sót câu hỏi "bằng bao nhiêu lần" (6 câu nợ/vốn của Dev cũ) | Yêu cầu `times` như "gấp bao nhiêu lần" |
| U4 | Verifier tin đơn vị mô hình khai, nên hỏi "điểm phần trăm" mà chỉ chia hai số vẫn lọt | Verifier tự suy đơn vị thật và báo khi không khớp |
| R1 | Mẫu số dưới 1 tỷ đồng vẫn ra số, ví dụ tăng trưởng 9.900% | `not_meaningful`, giống Semantic Layer |
| R2 | ROE hoặc nợ/vốn ghép từng bước vẫn ra số khi vốn chủ âm | `not_meaningful`, cảnh báo `negative_equity` |
| T1 | Trace của bước tính chỉ có số lượng ô | Có danh sách ô: chỉ tiêu, mã, kỳ, giá trị, `source_ref`, `source_report_id` |
| T2 | Bước trung gian mang kỳ và mã của đầu ra, sai ở 7/65 bước tính | Mang kỳ và mã của chính các ô nó dùng |
| T3 | Cùng một ô bị liệt kê hai lần vì hai kiểu nhãn kỳ | Liệt kê một lần |

U1, U2 và U4 có chung nguyên nhân: bộ thực thi và verifier suy đơn vị theo hai cách riêng. Nay cả hai dùng chung hàm `calc_unit` trong [schema.py](../../src/fin_assistant/c22/schema.py).

**Những điểm Lanh cần biết:**

- **U3 và U4 nằm trong `verifier.py`**, phần của Lanh. Nhờ Lanh rà lại trước khi gộp.
- **Verifier báo thêm một trường hợp:** `output_unit` khai khác đơn vị tính ra. Nếu kết quả đã đúng đơn vị câu hỏi yêu cầu thì bỏ qua, để không bắt mô hình sửa một câu đã đúng. Số lượt sửa ở chế độ `repair` có thể thay đổi.
- **Hết một lỗi báo nhầm:** lượt tra có `change="yoy"` mà không khai đơn vị từng bị coi là VND.
- **Nhân và chia với `times` nay được chấp nhận**, ví dụ nợ/vốn nhân vốn chủ ra nợ phải trả.
- **Chưa đổi prompt.** Prompt hiện chỉ hướng dẫn dùng `times` cho `ratio / ratio`. Nên bổ sung trường hợp VND/VND.

Mẫu số âm không bị chặn hàng loạt, vì D423 chia cho mức giảm tài sản và đáp án vẫn hợp lệ. Mọi mẫu VND trong 27 câu mới đều trên 1.000 tỷ, nên ngưỡng 1 tỷ không ảnh hưởng câu nào.

Ở đầu ra cuối, tập ô của cả 65 câu khớp với Gold, và mọi ô đều có `source_ref` cùng `source_report_id`. Trong 70 giá trị trung gian của TV4, 58 giá trị có trong trace. 12 giá trị còn lại do hai bên gộp phép khác nhau, ví dụ TV4 tính `A/B - 1` còn C2.2 dùng `pct_change`.

## 4. Những gì đã chạy đúng

- **Chia cho 0, gốc bằng 0, gốc âm trong `pct_change`:** trả `not_meaningful`, không có số.
- **Thiếu ô hoặc chưa công bố:** trả `missing_data` và truyền tới bước cuối. `first_error_step` chỉ đúng ô thiếu đầu tiên.
- **Cộng VND với tỷ lệ:** bị chặn khi thực thi, kể cả khi kế hoạch khai sai đơn vị.
- **Vòng lặp, tham chiếu thiếu, số thô trong `operands`:** bị từ chối khi đọc kế hoạch.

## 5. Quy ước `times`, `ratio`, `pp`

63 câu có đơn vị (trừ D425 và D426 là câu hỏi lại) đều nhất quán:

- Hỏi "gấp mấy lần", "gấp bao nhiêu lần" hoặc "bằng bao nhiêu lần" dùng `times`: 8 câu, gồm D415, D427 và 6 câu nợ/vốn cũ.
- Hỏi "điểm phần trăm" dùng `pp`: 4 câu, gồm D403, D414, D417, D418.
- Các câu còn lại dùng `VND` hoặc `ratio`.

**Hiền xem giúp:** 6 câu nợ/vốn cũ có thêm câu "tỷ lệ trả ratio" trong đề, trong khi Gold là `times`. Mô hình có thể hiểu theo hướng `ratio`.

## 6. Phép toán C2.2 chưa hỗ trợ

| Nhu cầu | Hiện trạng | Đề xuất |
|---|---|---|
| Trung bình 3 năm | Không viết được: `avg` chỉ nhận 2 số và không có hằng số để chia 3 | Cho `add` và `avg` nhận từ 2 số trở lên |
| Tổng 3 năm, trung bình 4 năm | Viết được bằng cách lồng các bước | Như trên, để kế hoạch ngắn hơn |
| Hằng số (chia 4 quý, so với mức 10%) | Bị từ chối | Giữ nguyên cho tới khi có câu Dev cần |
| Trị tuyệt đối, lớn nhất, nhỏ nhất, lũy thừa, CAGR | Bị từ chối | Giữ nguyên, trả `unsupported` |
| Xếp hạng hoặc lọc theo công thức tự ghép, `equity_total`, `nci` | Không hỗ trợ | Giữ nguyên, ghi vào giới hạn |
| Dùng bảng nhiều mã làm đầu vào phép tính | Chạy rồi báo `missing_input`, dễ nhầm là thiếu dữ liệu | Từ chối ngay ở verifier |
| Dòng tiền (CFO, CFI, CFF) | Bộ chuyển đổi có mã dòng tiền, C2.2 chưa có chỉ số | Thêm nếu Dev có câu hỏi |
| Trả hai kết quả trong một câu | Chỉ có một `output_step` | Ghi vào giới hạn |

## 7. Việc tiếp theo

| Người | Việc |
|---|---|
| Lanh | Rà thay đổi trong `verifier.py`, bổ sung prompt cho VND/VND, rồi chạy lại C2.2 với mô hình |
| Linh | Xác nhận ba ô HPG và bảng nguồn Dev 38 do Hiền đề xuất |
| Hiền | Quyết định câu "tỷ lệ trả ratio" trong 6 câu nợ/vốn cũ |

## Chạy lại

```powershell
python -m pytest tests/c22 -rs
```

Kết quả khi có đủ dữ liệu: 86 đạt, không test nào bị bỏ qua. Cần `dev-27-v1.1.zip` trong `runs/phase4/tv4-v1/handoff/` và `fact_financials_vn30_v2.0.csv` trong `data/snapshots/v2.0/`. Hai thư mục này đã được Git bỏ qua; không đưa dữ liệu lên Git.
