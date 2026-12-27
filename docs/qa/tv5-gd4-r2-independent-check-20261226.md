# TV5: kiểm độc lập hai lượt C2.2 Dev-27 tại `2f13aac`

Ngày 26/12/2026, TV5 kiểm SHA-256 hai ZIP log, chấm cả hai bằng cùng `scripts/score_phase4.py`, cùng Gold Dev-27 có `accepted_periods` đã dùng trong [kiểm r1](tv5-gd4-r1-independent-check-20261226.md), ở chế độ `repair`, seed 11. Gold chuẩn hóa có SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6`; manifest mã bộ chấm là `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`.

| Lượt | Đúng hành vi / 27 | Đúng đáp án số / 23 | Sai âm thầm | Lỗi thực thi |
|---|---:|---:|---:|---:|
| Lanh r2, ZIP `7ad0b1fd…` | **21** | **17** | **1** | 5 |
| Hiền, ZIP `b06a3a3b…` | **17** | **14** | **1** | 8 |

Summary kèm ZIP của Lanh ghi 20/27, 16/23, 2 sai âm thầm. Chênh lệch là **D422**: output ghi `2023Q4`, thuộc `accepted_periods` đã đăng ký bên cạnh `FY2023` và `2023-12-31`; TV5 nhận là đúng. Summary kèm ZIP của Hiền khớp cả ba số TV5.

**10 mã lệch quyết định chấm giữa hai lượt:** D404, D405, D410, D411, D414, D415, D417, D418, D425, D427. Hiền đúng/Lanh lỗi thực thi ở D404, D410; Lanh đúng/Hiền lỗi thực thi ở D405, D414, D415, D417, D418; D425 đúng ở Lanh nhưng Hiền ghi kỳ `2024Q4` thay vì `FY2024`; D411 và D427 đều sai nhưng khác loại lỗi.

Để tái lập điểm, **D414 chỉ nhận `FY2025`** và **D427 chỉ nhận `FY2023`** theo phiếu kỳ đang dùng. Hai mục mang trạng thái `pending_tv5` tại thời điểm chấm. Ngày 27/12/2026, Linh (TV5) đồng ý duyệt đúng hai danh sách kỳ trên và Hiền (TV4) ghi nhận. Phạm vi phê duyệt gồm D414 và D427 của Dev-27. Điểm r1 và r2 đã dùng chính các kỳ này. D414 đúng ở lượt Lanh và lỗi thực thi ở lượt Hiền. D427 lỗi thực thi ở lượt Lanh; lượt Hiền trả `FY2023`, `times` nhưng giá trị ngoài dung sai.

Phiếu đối chiếu hash TV4 bàn giao ghi hai cấu hình chỉ khác CRLF/LF và 27 bản ghi câu hỏi theo thứ tự giống nhau; Gold/solutions giống nhau sau khi bỏ `accepted_periods`. TV5 xác nhận **các hash và cờ dữ liệu trong phiếu khớp metadata của hai log**, nhưng chưa nhận hai file config/gói Dev gốc để tự kiểm so byte. Model digest, phiên bản Ollama và phản hồi đầu tiên ở các câu lệch còn chờ TV3 đối chiếu. Do đó **không quy chênh lệch 21/27 so với 17/27 chỉ cho dao động ngẫu nhiên khi chạy lại**. TV5 giữ phiếu, log, Gold và quyết định từng câu trong `runs/tv5-audit/r2-independent-20261226/`, không đưa lên Git.
