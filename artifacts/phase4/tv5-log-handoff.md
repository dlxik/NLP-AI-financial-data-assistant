# Bàn giao log Dev cho TV5

Mỗi ZIP có tệp `.zip.sha256` cùng tên. Các gói log gồm dự đoán, trace và số liệu runner. TV5 chấm độc lập với Gold đã đăng ký cho đúng tập và phiên bản.

| Gói | Phạm vi |
|---|---|
| `linh-probe-and-r2-first-responses.zip` | Kết quả probe D414/D418 của cả hai máy, phiên bản Ollama, model digest, hash request và phản hồi đầu của 10 ca TV5 liệt kê ở r2. |
| `exp-dev27-7b-full-c22-v08-r2-2f13aac.zip` | Log C2.2 r2 Dev-27 gốc của Lanh. |
| `linh-dev27-7b-c22-240f623.zip` | Log C2.2 Dev-27 gốc ở `240f623`. |
| `linh-set-b-7b-c22-240f623.zip` | Log C2.2 bộ B ở `240f623`. |
| `linh-set-b-7b-39f264d.zip` | C2.2 `repair` trên bộ B tại `39f264d`. Chấm cục bộ đạt 13/27 đúng hành vi, 10/23 đúng số và 7 sai âm thầm. |
| `exp-dev27-7b-c21-v211.zip` và `exp-dev27-b-7b-c21-v211.zip` | Log C2.1 đối chứng trên Dev-27 gốc và bộ B. |
| `exp-dev27-7b-full-c22-v08-r1.zip` và `exp-dev27-b-7b-full-c22-v08-r1.zip` | Log C2.2 r1 trên Dev-27 gốc và bộ B. |
| `linh-dev38-pdf-candidate-7b-099e726.zip` | Cả C2.1 và C2.2 trên cùng Dev-38 `pdf-candidate` tại `099e726`. |
| `linh-dev38-pdf-candidate-7b-39f264d.zip` | C2.2 `repair` trên Dev-38 `pdf-candidate` tại `39f264d`. Chấm cục bộ đúng 32/38 câu, có 5 sai âm thầm. |
| `linh-new-wording-utf8-240f623.zip` và `linh-new-wording-utf8-c777102.zip` | Hai lượt C2.2 trên 8 cách hỏi mới đã kiểm UTF-8. |

Probe cho thấy D414 và D418 lệch ngay phản hồi đầu dù SHA-256 request và model digest trùng. Hiền dùng Ollama `0.40.26`, Lanh dùng `0.5.7`. Hai môi trường còn khác runner và dùng VRAM. Chưa cô lập được từng yếu tố, nên chênh lệch r2 21/27 và 17/27 chưa đo được mức dao động khi chạy lại trên cùng một môi trường.

Dev-38 và bộ B tại `39f264d` đã hoàn tất. Điểm chấm cục bộ của bộ B bằng mốc `240f623` theo cả ba chỉ số. Dev-27 gốc được tách khỏi hàng đợi trên máy Lanh để Hiền chạy riêng. Cổng Dev vẫn chưa khóa chạy mù theo [phiếu TV5 ngày 27/12](../../docs/qa/tv5-gd4-new-dev-independent-check-20261227.md).
