# Kịch bản quay demo 2 phút 30 giây

Áp dụng đúng giao diện `http://127.0.0.1:8501` và bốn preset hiện có, đã chạy thử dịch vụ trên Snapshot v2.0 ngày 29/12/2026. Đây là demo C2.2 chạy kế hoạch Offline JSON: dữ liệu được tra và phép tính được thực thi thật; kế hoạch của preset đã được chuẩn bị trước. Không dùng đoạn này làm bằng chứng LLM tự sinh kế hoạch từ câu hỏi mới.

## Chuẩn bị màn hình

1. Mở app, để trình duyệt toàn màn hình, tắt thông báo, thu phóng đủ để đọc được kết quả.
2. Trong sidebar, ô **Tệp Snapshot CSV** trỏ đến `data/snapshots/v2.0/fact_financials_vn30_v2.0.csv`. Cần thấy dòng xanh **Snapshot thật: 9578 dòng · 26 mã**.
3. Phần chọn phương pháp tùy chỉnh không điều khiển bốn preset: bốn nút mẫu đều dùng Offline JSON. Không chọn một nhãn LLM rồi nói các preset là gọi LLM.
4. Chạy thử cả bốn nút trước khi ghi hình, kiểm đoạn cuộn xuống bảng bước tính và ô nguồn. Bấm preset là đã chạy ca đó, không cần bấm nút chạy câu tùy chỉnh lần nữa.
5. Chỉ mở PDF nếu cột PDF nguồn thực sự có liên kết khớp. Nếu chưa có locator, dừng ở mã báo cáo và `source_ref`; không thêm cảnh PDF khác phiên bản để thay thế.

Đặt dòng phụ đề trong 12 giây đầu: **“Minh họa C2.2 Offline JSON — kế hoạch dựng sẵn, thực thi trên dữ liệu thật/giả lập có ghi rõ”**. Nhãn kho thật ở sidebar không có nghĩa mọi preset dùng kho thật: preset AAA, SYN_BANK và thiếu dữ liệu dùng kho giả lập riêng.

## 0:00–0:12 · Giới thiệu

**Thao tác:** để giao diện toàn cảnh với tiêu đề và bốn nút ca mẫu; chỉ vào dòng Snapshot thật ở sidebar.

**Lời đọc:**

> Đây là giao diện trợ lý hỏi đáp tài chính của nhóm. Đoạn demo này dùng kế hoạch dựng sẵn để minh họa phép tính, nguồn dữ liệu và cách hệ thống xử lý câu hỏi cần làm rõ.

## 0:12–0:55 · Tính nhiều bước trên dữ liệu giả lập

**Thao tác:**

1. Bấm **“1. Ca đúng nhiều bước (AAA — giả lập)”**.
2. Cho người xem đọc câu hỏi khoảng 3 giây: “Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?”
3. Chỉ vào **“1. Câu hiểu lại (Phân rã & Ngữ nghĩa)”**: mã AAA, kỳ 2024Q3.
4. Chỉ vào **“2. Kết quả số & Trạng thái”**: `ok`, khoảng 42,86%.
5. Cuộn đến **“3. Từng bước phép tính & Công thức áp dụng”**, giữ bảng bước tính đủ lâu để xem bốn dòng.

**Lời đọc:**

> Với mã giả lập AAA, câu hỏi yêu cầu lấy lợi nhuận gộp chia cho giá vốn. Hệ thống tra doanh thu 1.500 tỷ và lợi nhuận gộp 450 tỷ, lấy hiệu để được giá vốn 1.050 tỷ, rồi tính 450 chia 1.050, bằng khoảng 42,86 phần trăm. Bảng bên dưới cho phép kiểm từng bước, thay vì chỉ nhìn vào đáp án cuối.

**Phụ đề:** `Dữ liệu giả lập AAA | 4 bước | 450 / (1.500 − 450) ≈ 42,86%`.

**Ý cần nói đúng:** Đây không phải biên lợi nhuận gộp 450/1.500 = 30%. Mẫu số đề hỏi là giá vốn 1.050 tỷ. Lợi ích của kế hoạch là cho người xem thấy mẫu số đã được tính thế nào.

## 0:55–1:30 · Kết quả trên Snapshot thật và nguồn đầu vào

**Thao tác:**

1. Cuộn lên và bấm **“2. Ca đúng Snapshot thật (FPT ROE FY2024 — B0 / C2.2)”**.
2. Cho thấy mã FPT, chỉ số `roe_ttm`, kỳ `TTM@2024-12-31`, trạng thái `ok`, kết quả khoảng 28,68%.
3. Mở công thức ở mục 3, rồi cuộn xuống **“5. Ô đầu vào và báo cáo nguồn”**.
4. Chỉ vào ba ô đầu vào, `source_report_id`, `source_ref`, `report_version`. Nếu cần, cuộn ngang bảng đến đúng cột nguồn.

**Lời đọc:**

> Với dữ liệu thật, nhóm minh họa ROE cổ đông mẹ FPT năm 2024. Snapshot đang dùng trả kết quả khoảng 28,68 phần trăm. Người xem có thể kiểm công thức, ba ô đầu vào, mã báo cáo và phiên bản nguồn. Khi có bảng đối chiếu đã xác minh, giao diện còn hiển thị liên kết đến trang PDF tương ứng.

**Phụ đề:** `Snapshot v2.0 thật | FPT | nguồn và phiên bản báo cáo`.

**Ý cần nói đúng:** Preset này lookup một chỉ số ROE chuẩn và có ba ô nguồn; không phải kế hoạch nhiều bước do LLM vừa sinh. Số 28,68% thuộc Snapshot v2.0, không thay bằng số khoảng 28,63% trong bộ Dev-38 `pdf-candidate`, vì hai bộ dùng phiên bản nguồn khác nhau. Không hứa liên kết PDF đã có nếu bảng đang ghi 0 liên kết.

## 1:30–1:55 · Hỏi lại khi chỉ tiêu mơ hồ

**Thao tác:**

1. Cuộn lên, bấm **“3. Ca hỏi lại (Ngân hàng hỏi doanh thu thuần)”**.
2. Chỉ trạng thái `needs_clarification`, các lựa chọn làm rõ, mã SYN_BANK và kỳ FY2024.
3. Nếu phần thông báo chưa nằm trong khung hình, cuộn xuống mục 4 để thấy câu hỏi lại.

**Lời đọc:**

> Với ngân hàng giả lập SYN_BANK, câu hỏi doanh thu thuần cần được làm rõ theo quy tắc của hệ thống. Trợ lý hỏi người dùng muốn thu nhập lãi thuần hay tổng thu nhập hoạt động. Mã và kỳ được giữ nguyên, và hệ thống chưa trả một con số thay cho lựa chọn của người dùng.

**Phụ đề:** `needs_clarification | Giữ SYN_BANK và FY2024 | Chưa trả số`.

## 1:55–2:20 · Báo thiếu dữ liệu theo thời điểm hỏi

**Thao tác:**

1. Bấm **“4. Ca thiếu dữ liệu (Kỳ chưa công bố tại as_of_date)”**.
2. Cho thấy câu cần quý 3/2024 nhưng ngày hỏi của ca mẫu là 15/11/2023.
3. Chỉ trạng thái `missing_data`, không có giá trị kết quả và thông báo bước lỗi Q1.

**Lời đọc:**

> Ca cuối hỏi chênh lệch lợi nhuận gộp quý 3/2024 với quý 3/2023, nhưng đặt thời điểm hỏi ở tháng 11/2023. Dữ liệu quý 3/2024 chưa có tại thời điểm đó. Hệ thống báo thiếu dữ liệu ở bước tra cứu đầu tiên, thay vì dùng số tương lai để trả lời.

**Phụ đề:** `Dữ liệu giả lập | as_of 15/11/2023 | missing_data tại Q1`.

## 2:20–2:30 · Xuất hồ sơ kiểm tra lại

**Thao tác:** quay lại ca FPT nếu đã tập thao tác đủ nhanh, cuộn xuống nút **“Tải hồ sơ tái lập (JSON)”** và bấm tải. Có thể giữ ca thiếu dữ liệu để tải nếu việc chuyển ca làm quá thời lượng. Không cần mở toàn bộ JSON trên video.

**Lời đọc:**

> Cuối cùng, người dùng có thể tải hồ sơ JSON chứa kết quả, kế hoạch và dữ liệu truy vết để kiểm tra lại. Đây là cách nhóm làm câu trả lời minh bạch hơn.

Kết thúc đúng 2:30. Không để đoạn tải file hoặc cuộn trang trống kéo dài.

## Nếu giảng viên yêu cầu nhập một câu mới và gọi LLM

Đây là nhánh trình diễn bổ sung, cần tập trước; không trình bày như một phần đã được preset kiểm chứng.

1. Ở sidebar chọn **“C2.2 (LLM)”**, cấu hình **“Ollama qwen2.5:7b (mạnh hơn)”**, đường dẫn `configs/llm.phase4.ollama7b.json`.
2. Trong phần câu hỏi tùy chỉnh, nhập câu AAA ở cảnh đầu, bật **“Chạy trên kho giả lập tích hợp (AAA, SYN_BANK, SYN_E)”**, ngày hỏi 15/02/2025.
3. Bấm nút chạy câu hỏi. Ghi hình phản hồi và kế hoạch thực tế; nếu cắt thời gian chờ trong video thì thêm chú thích. Kế hoạch LLM có thể khác preset và có thể lỗi.
4. Có thể mở **“Chi tiết vận hành LLM (Số lượt gọi, Token, Độ trễ, Phiên bản)”** và lịch sử sửa nếu có. Kết quả chỉ được báo theo lần chạy thật.

Nếu Ollama chưa bật hoặc model chưa nạp, dùng video đã quay từ lần chạy được kiểm trước; phân biệt rõ phát lại với chạy trực tiếp. Không thay kết quả lỗi của một lần gọi bằng output preset rồi gọi đó là cùng một lần chạy LLM.

## Chuẩn bị cho người đứng thuyết trình

Lanh dẫn: “Video minh họa bộ thực thi và giao diện kiểm chứng. Phần đánh giá khả năng LLM sinh kế hoạch được đo riêng trong các thí nghiệm vừa trình bày.”

Nếu bị hỏi “có nhập câu mới được không?”: app có phần câu hỏi tùy chỉnh và chế độ LLM. Bốn nút vừa quay là ca dựng sẵn phục vụ kiểm chức năng; số liệu đánh giá LLM lấy từ log Dev/Test được chấm độc lập, không lấy từ video preset.
