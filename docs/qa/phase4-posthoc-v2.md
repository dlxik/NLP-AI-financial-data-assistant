# Hậu kiểm dữ liệu và truy vấn C2

Ngày 15/12/2026. Phạm vi gồm Snapshot nghiên cứu v2.0, phép thử tổng hợp ngoài Test và kiểm thử hồi quy. Mốc so sánh chính thức vẫn là session GĐ3 với scorer v1.2.

## Quy tắc chọn nguồn

Tại ngày hỏi, chọn bản đã công bố gần nhất cho từng khoản mục. Khi nhiều bản cùng ngày, thứ tự phiên bản quyết định. Snapshot nghiên cứu kế thừa các bản công bố hiện có trong v1.0. Các kỳ có nhiều ngày công bố được lưu thêm dòng wide trung gian để truy vấn sớm chỉ nhìn thấy các khoản mục đã công bố. Lịch sử PDF đầy đủ hơn sẽ cần một đợt thu thập riêng.

Bản dựng áp dụng danh sách ngoại lệ của cuộc kiểm toán nguồn GĐ2. BID và GVR có hai fact sai mốc phiên bản; GAS có một fact thiếu xác nhận từ PDF. Cả ba được cách ly, cùng một fact vốn chủ phụ thuộc vào ô GVR. Danh sách fact và SHA-256 nằm trong [manifest](../../data/reference/snapshot_v2.0_manifest.json). Kết quả có 9.578 dòng long và 868 dòng wide. CSV được bàn giao nội bộ.

## Đối chiếu Gold

Script đối chiếu đọc công thức niêm phong, tra các ô theo ngày hỏi trên v2.0 và ghi cả nguồn lẫn giá trị tính lại. Với 42 câu, 11 nằm trong dung sai, 25 ngoài dung sai, 4 thiếu đầu vào và 2 cần hỏi lại. Phạm vi của các số đếm này là toàn bộ 42 câu; phép kiểm 6/14 trong báo cáo GĐ3 dùng mẫu chẩn đoán riêng. Tệp chi tiết nằm trong `runs/phase4/gold-reconciliation-v2.json`. Muốn dùng các giá trị mới làm Gold chính thức cho một thí nghiệm khác, người rà độc lập còn phải xác nhận phiên bản PDF và các ô thiếu.

## C2 và cảnh báo nghiệp vụ

C2 nhận hai toán hạng chỉ rõ chỉ tiêu và kỳ của cùng doanh nghiệp. Ba phép ghép hiện có là cộng, trừ và chia hai toán hạng cùng đơn vị. Truy vấn lọc rồi xếp hạng dùng cùng một chỉ tiêu, ngưỡng, chiều sắp xếp và số lượng kết quả. Đầu ra lưu công thức và ô nguồn. Khi mẫu số bằng 0, hai toán hạng khác đơn vị hoặc thiếu ô cần tính, hệ thống trả trạng thái và thông tin để truy vết. Với yêu cầu hỏi lại, hệ thống giữ mã và kỳ đã biết; kỳ thực sự chưa xác định vẫn để trống.

Chế độ hậu kiểm A/B kiểm tra đơn vị của chỉ tiêu trong danh mục, doanh thu thuần của ngân hàng và độ cụ thể của cảnh báo thiếu ô hoặc mẫu số gần 0. Khi phát hiện vi phạm nghiệp vụ, runner ghi lỗi cụ thể và dừng lượt đó. Các kiểm tra này chỉ phát hiện được sai lệch nằm trong quy tắc đã mã hóa.

## Ví dụ kiểm tra ngoài Test

Câu giả lập yêu cầu lấy lợi nhuận gộp của AAA quý 3/2024 trừ quý 3/2023. Hai ô nguồn là 450 và 360 tỷ đồng. C2 với Ollama qwen2.5:3b, seed 11, trả 90 tỷ đồng và hai đầu vào sau một lần gọi. Bản C GĐ3 tại commit `59f2a3a` được chạy riêng trên cùng câu giả lập, cùng mô hình, seed và dữ liệu; sau 3 lần gọi kết thúc với `c_language_error`. Hai log đối chiếu nằm ở `runs/phase4/synthetic-ollama-c1.json` và `runs/phase4/synthetic-ollama-c2.json`. Kết quả này xác nhận đường đi từ câu tiếng Việt qua mô hình đến bộ thực thi trên một ví dụ. Độ chính xác tổng quát của C2 trên câu hỏi mới vẫn cần đánh giá trên tập giữ riêng.

## Chạy lại

Từ thư mục gốc, dùng môi trường Python của dự án và đặt `PYTHONPATH=src`. Các lệnh dưới đây lần lượt dựng Snapshot, đối chiếu Gold và chạy Dev bằng Ollama. Dùng thư mục kết quả mới cho mỗi lần đánh giá Dev.

```powershell
python scripts/build_phase4_snapshot.py
python scripts/reconcile_phase4_gold.py
python scripts/run_phase3_dev_eval.py --posthoc --methods A,B,C --wide-csv data/snapshots/v2.0/fact_financials_wide_v2.0.csv --out-dir runs/phase4/dev-v2-001
```


## So sánh C2.0 và C2.1 trên công thức nhiều bước

C2.1 cho phép dùng dấu ngoặc, cộng, trừ, nhân với tỷ lệ, chia và lấy trung bình hai toán hạng. Mỗi chỉ tiêu tham chiếu được tra theo mã, kỳ và ngày hỏi trong Semantic Layer. Bộ thực thi kiểm đơn vị, mẫu số, giới hạn chiều dài công thức và ghi các ô nguồn. Có thể chọn bản này cho Dev bằng hai tùy chọn `--posthoc --c-version c-query-2.1`.

Ngày 15/12/2026, nhóm thử ba câu giả lập cho doanh nghiệp AAA, với qwen2.5:3b qua Ollama, seed 11, mỗi câu một lần gọi. Cùng một câu và cùng dữ liệu cho cả hai phiên bản. Tiêu chí đúng gồm trạng thái, giá trị, đơn vị, mã và kỳ. Đây là phép kiểm chức năng có hướng dẫn: ví dụ trong prompt C2.1 đã minh họa cách viết tỷ số và hàm trung bình.

| Phép tính trên dữ liệu giả lập | Đáp án tính tay | C2.0 | C2.1 |
|---|---:|---|---|
| Lợi nhuận gộp chia cho giá vốn | 450 / (1.500 − 450) ≈ 42,86% | Lỗi truy vấn | Đúng |
| Doanh thu trừ lợi nhuận gộp rồi trừ lợi nhuận sau thuế toàn tập đoàn | 890 tỷ đồng | JSON không đọc được | Sinh nhãn kỳ ngoài ngôn ngữ |
| Trung bình cộng lợi nhuận gộp quý 3 của hai năm | 405 tỷ đồng | Trả 0,6 | Chọn thao tác lọc thiếu điều kiện |

C2.1 đúng 1/3 câu và C2.0 đúng 0/3 ở lần đầu. Bộ thực thi C2.1 tính đúng cả ba khi nhận công thức chuẩn trong kiểm thử tự động. Hai ca còn sai ở lượt chạy mô hình cho thấy cần cải thiện khâu chọn thao tác và gắn kỳ. Kết quả trên 42 câu của slide 12 đang thuộc phiên C2.0. Log so sánh từng câu được giữ trong `runs/phase4/c21-synthetic-compare/`.
