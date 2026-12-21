# TV5 — Quy ước chấm GĐ4 và điều kiện khóa (bản ứng viên)

**Trạng thái:** ứng viên N1–N2, chưa có xác nhận của cả nhóm; không dùng để thay điểm GĐ3 đã niêm phong. Ngày lập: 19/12/2026. Căn cứ: [kế hoạch GĐ4](ke-hoach-cai-thien-gd4.md), bản nháp [bàn giao TV4](https://github.com/dlxik/NLP-AI-financial-data-assistant/blob/4c31918/docs/qa/tv4-gd4-ban-giao.md), Output Contract v0.1 và scorer v1.2. Mọi ngoại lệ sau khi xem đầu ra mù phải ghi như phân tích hậu kiểm, không được âm thầm đổi Gold hoặc quy tắc chấm chính.

## 1. Mẫu số và các đại lượng

Chấm **từng job** theo `(question_id, phương pháp, phiên bản, first_pass/repair, seed)`. Job lỗi, thiếu, JSON sai hoặc Output Contract không hợp lệ vẫn nằm trong mẫu số `N`. Không gộp ba seed thành 108 câu độc lập. Dùng cùng một bộ Gold và cùng mã scorer cho C2.1/C2.2; B0/A/B chỉ là đối chứng nếu cấu hình đã đăng ký.

| Đại lượng | Quy tắc |
|---|---|
| `A` — có trả lời | `status=ok` hoặc `empty_valid`; bảng lọc hợp lệ 0 dòng là câu trả lời. |
| `W` — sai trong các lượt đã trả lời | Có trả lời nhưng không đúng hoàn toàn về trạng thái, loại đầu ra, mã, kỳ, metric, đơn vị, giá trị trong dung sai, dòng bảng, ứng viên/cảnh báo bắt buộc. |
| Đúng toàn bộ | `(A−W)/N`; hành động hỏi lại đúng không tăng `A`, nhưng tăng đúng hành vi. |
| Sai âm thầm | Có trả lời sai mà không có cảnh báo **đúng mã và định vị** được Gold yêu cầu. Cảnh báo chung chung không miễn lỗi. Báo riêng số đếm và tỷ lệ trên `N`. |
| Đúng hành vi | Đầu ra khớp toàn bộ Gold, gồm cả hỏi lại, báo thiếu, từ chối đúng và bảng rỗng hợp lệ. |
| Hỏi thừa | `needs_clarification` khi Gold không yêu cầu hỏi lại. Không tính là câu đã trả lời. |
| Từ chối / lỗi kỹ thuật | Đếm riêng `not_applicable`/`unsupported` và các `collection_status`, `error_type`; không gộp với hỏi thừa hoặc thiếu dữ liệu. |

## 2. Những ca phải phân biệt trước khi xem Test mới

- **Số:** so đúng `ticker`, `period`, `unit`, `metric`, `value`. Với `ratio`/`pp` dùng `math.isclose(value, gold, abs_tol, rel_tol)` sau khi đã thống nhất cùng đơn vị; VND dùng phép so chính xác ở mục kế tiếp. Bản nháp TV4 đang đề nghị `abs_tol=1 VND` hoặc `1e-10` ở thang phân số, `rel_tol=0`; đây là **đề nghị**, chưa phải Gold khóa. Không nới dung sai chỉ vì thấy đầu ra sát đáp án.
- **Độ chính xác VND:** số nguyên lớn hơn `2^53` không thể bảo toàn từng đồng qua `float`. Với ca `ok/single/VND`, Gold GĐ4 dùng **số nguyên JSON**, hoặc kèm `value_exact="tử/mẫu"` trong Gold khi phép bình quân tạo VND phân số; `value` vẫn là số hiển thị tương thích contract. Bộ chấm nạp bằng `phase4_gold_from_dict` và so với phân số chính xác, không lấy `float` Gold làm chuẩn. Phiếu riêng TV5 có ca bình quân VND phân số; chưa xem Gold TV4 và chưa khóa cách biểu diễn này. Runner nên xuất số nguyên JSON khi kết quả nguyên; với kết quả phân số, phải giữ biểu diễn gốc để kiểm toán trước khi áp dụng dung sai 1 VND. Không dùng loader GĐ3 ép `float` cho phép kiểm 1 VND của GĐ4.
- **Điểm phần trăm:** `pp` lưu thang phân số: `-0.02` biểu thị `-2` điểm %. `-2.0 pp` không đồng nhất với `-0.02 pp`. Bất kỳ đổi thang nào phải làm tất định trên Gold trước khi khóa, cùng lúc đổi `abs_tol` và giữ `rel_tol`.
- **Số lần:** Output Contract mục 5.4 định nghĩa `times` cho “gấp mấy lần”, khác `ratio` (tỷ lệ phần trăm). TV4/TV2 đã chốt **D415 và D427** dùng `times`; main chứa Dev v1.1 đã cập nhật, giữ nguyên giá trị và dung sai. Prototype C2.2 cần kiểm đường xuất `plan.output_unit` để bảo đảm kết quả cuối thực sự mang `times`, còn ROE/ROA trung gian vẫn là `ratio`. TV5 không đổi Gold sau khi xem đầu ra mô hình.
- **Kỳ:** câu hỏi năm tài chính dùng `FY2024` nếu Gold đã duyệt như vậy. `TTM@2024-12-31` *có thể* phủ bốn quý cùng năm nhưng **không mặc nhiên tương đương**: còn phải chứng minh cửa sổ số liệu, chỉ tiêu, phạm vi sở hữu, ngày công bố và phiên bản nguồn bằng nhau. Nếu có ngoại lệ, đăng ký theo từng `question_id` kèm bằng chứng **trước phiên mù**, áp dụng cho mọi phương pháp. `2024Q4` tuyệt đối không tự đồng nhất `FY2024`; số dư cuối năm và dòng phát sinh cả năm là hai loại kỳ khác nhau.
- **Bảng rỗng:** `empty_valid` chỉ đúng nếu dữ liệu đủ, phép lọc hợp lệ và `rows=[]`; đây là một câu đã trả lời. `missing_data` không phải bảng rỗng và không tăng `A`.
- **Hỏi lại:** đúng `needs_clarification` phải có lựa chọn Gold yêu cầu. Với xung đột ROE, `roe_basis` được khai triển thành `roe_ttm` và `roe_total` đúng quy tắc v1.2. Bản GĐ4 còn yêu cầu **giữ ticker và period đã biết** ngay cả khi không trả số. Một câu `ok` bị hỏi lại là hỏi thừa.
- **Metric ghép:** Gold `metric=null` cho 9 họ ghép; output vẫn phải là chuỗi có nội dung và không phải `unresolved` (kể cả khi có khoảng trắng bao quanh). Không tự đặt một metric Gold mới sau khi thấy dự đoán.
- **Cảnh báo:** chỉ công nhận code, message và định vị theo Output Contract; cảnh báo bắt buộc từ Gold là điều kiện đúng hành vi, không phải trang trí. Không thêm warning bắt buộc chỉ sau khi thấy mô hình trả sai.

Mã ứng viên GĐ4 nằm ở `src/fin_assistant/evaluation/phase4_policy.py`; nó bọc scorer v1.2, không sửa hành vi chấm GĐ3. Test tổng hợp ở `tests/evaluation/test_phase4_policy.py` bao phủ số sai, kỳ, mã, đơn vị, `pp` lệch ×100, ô thiếu, bảng rỗng, hỏi thừa và hỏi lại đúng. Các ca này không lấy từ Test riêng.

`evaluate_phase4` tái dùng kiểm job/Output Contract và bootstrap cụm theo họ của GĐ3, nhưng tiêm quy tắc ca GĐ4; tên job `C2.1`/`C2.2` được đối chiếu với `output.pipeline="C"`. Hàm GĐ3 mặc định giữ nguyên scorer và nhãn báo cáo cũ. **Không dùng số điểm từ `scripts/run_phase4_c22_eval.py` làm điểm chính thức:** wrapper Dev của TV3 hiện ép metric-null thành sentinel `__non_empty__`, chưa bắt mã/kỳ trong mọi hành động và nạp VND qua `GoldCase.from_dict` kiểu float. Nó còn có thể nhận `" unresolved "` trong khi bộ chấm TV5 bác bỏ. TV3 có thể giữ công cụ này để gỡ lỗi Dev, nhưng trước khi báo điểm phải chuyển sang cùng scorer TV5 hoặc đối chiếu từng trường hợp khác biệt.

## 3. Trình tự rà độc lập và niêm phong

1. TV4 gửi riêng gói 36 câu + SHA-256. TV5 kiểm hash, số lượng **9 họ × 4 câu**, phân bố dự kiến **30 số/3 thiếu/3 hỏi lại**, sáu cặp đối lập, rồi chỉ mở **câu hỏi** và PDF/manifest nguồn do Chi cung cấp. Không đọc `solutions.json`, Gold của TV4 hay log mô hình trước khi nộp phiếu đầu.
2. Với từng câu, ghi ticker, ngày hỏi, kỳ yêu cầu, kỳ của từng ô nguồn, `source_report_id`/phiên bản/ngày công bố, trang/dòng PDF, phép tính từng bước, giá trị thô, đơn vị, giá trị chấm và lý do của mọi ô chưa xác minh. Với câu hỏi lại, giữ mã và kỳ trong phiếu, ghi hai lựa chọn. Ghi riêng kết luận trùng nghĩa với 27 Dev, 38 Dev cũ, pilot và 42 Test cũ. Không sửa mẫu để nâng điểm.
3. Gửi phiếu nhãn ban đầu cho TV4 qua kênh riêng; TV4 đối chiếu hai bản và xử lý từng bất đồng, **giữ cả hai nhãn gốc**. Chi quyết định ô nguồn/phiên bản hoặc ghi `source_unverified`; không suy số từ bản công bố sau ngày hỏi.
4. Chỉ khi N7 đạt, khóa hash của câu hỏi, Gold, Snapshot, scorer, mã chạy, cấu hình model, seed và ngân sách. Chạy thử tái lập trên Dev trước; TV4 chỉ giao câu hỏi cho runner và gửi log riêng cho TV5. Mọi phiên lỗi được giữ nguyên trong hồ sơ.

**Tình trạng đầu vào ngày 20/12/2026:** đã nhận và kiểm SHA-256 của gói 36 câu (`3bedf6b3…`) và Snapshot v2.0 (`feb42aa1…`); CSV Snapshot khớp hash công bố `9e299c28…`. TV5 đã lập phiếu tính độc lập sơ bộ 30 số/3 thiếu/3 hỏi lại và sáu cặp đối lập trong `runs/tv5-audit/`, chưa mở Gold TV4 hoặc log mô hình. Phân tích ô nguồn có 52 mã báo cáo riêng biệt; gói Chi hiện chỉ có 12 PDF bằng chứng cho ca đối soát cũ, **chưa có PDF của 52 báo cáo dùng cho bộ 36 câu mới**. Bảng yêu cầu nguồn chi tiết kèm SHA đã chuẩn bị riêng cho TV1. Vì vậy phiếu còn `pdf_checked=false` và không được gọi là Gold đã khóa. `D415`/`D427` đã được TV4/TV2 đồng ý dùng `times` và Dev v1.1 trên main đã cập nhật. Hash nháp không phải chữ ký nghiệm thu.

## 4. Báo cáo khi có phiên mù

Bảng riêng cho 42 câu đã mở, 27 Dev mới, 38 Dev cũ và 36 câu giữ riêng; không dùng điểm hậu kiểm thay điểm mù. Mỗi dòng: phiên bản, phương pháp, seed, chế độ, `N`, `A`, `W`, đúng toàn bộ, đúng hành vi, sai âm thầm, hỏi thừa, từ chối, lỗi kỹ thuật, số lần gọi, thời gian và chi phí. Báo cả số đếm lẫn tỷ lệ, đặc biệt đúng số **trong nhóm 30 câu có đáp án số**, để tránh mô hình có vẻ tốt hơn chỉ nhờ hỏi lại nhiều.

Bootstrap **2.000 lần theo 9 họ**; mỗi lần lấy lại họ và dùng **cùng lần lấy mẫu cho C2.1/C2.2**. Báo CI cho chênh lệch cặp và độ dao động giữa seed, không gọi 108 lượt là 108 câu độc lập. Sáu cặp đối lập được chấm riêng: cả hai vế phải đúng; không gộp thành hai năng lực độc lập. Faithfulness giữ `chưa đo` nếu chưa làm phép hoán đổi nguồn. Báo cả trường hợp C2.2 kém C2.1.

## 5. Những quyết định cần cả nhóm xác nhận ở cuối N2

- Chấp nhận/chỉnh quy tắc giữ mã-kỳ cho **mọi** trạng thái GĐ4 và không tự đồng nhất FY với TTM.
- Đã chốt `D415`/`D427` là `times`; TV3 xác nhận và kiểm thử đường xuất C2.2 hỗ trợ đúng đơn vị kết quả này.
- Chốt biểu diễn Gold chính xác cho các phép bình quân VND có phân số, trước khi niêm phong; không dựa vào float Gold để đối chiếu từng đồng.
- Xác nhận dung sai, thang `pp`, 9 metric Gold null, candidates ROE, các mã cảnh báo bắt buộc và cách tính sai âm thầm.
- Chốt cấu hình, số seed, giới hạn gọi, phần cứng và ngưỡng Dev (đề xuất: đúng hành vi ít nhất 19/27, sai âm thầm không quá 2/27 ở seed 11 sau sửa; đúng số trong nhóm số tăng so với C2.1, không tăng sai âm thầm trên Dev cũ).
- Chốt ai giữ gói 36 câu/PDF, lịch niêm phong và cách gửi log. Không chạy mù trước khi những điều trên có chữ ký.
