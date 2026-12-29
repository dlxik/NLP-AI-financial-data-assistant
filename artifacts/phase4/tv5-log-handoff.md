# Bàn giao log Dev cho TV5

Mỗi ZIP có tệp `.zip.sha256` cùng tên. Các gói log gồm dự đoán, trace và số liệu runner. TV5 chấm độc lập với Gold đã đăng ký cho đúng tập và phiên bản.

| Gói | Phạm vi |
|---|---|
| `linh-probe-and-r2-first-responses.zip` | Kết quả probe D414/D418 của cả hai máy, phiên bản Ollama, model digest, hash request và phản hồi đầu của 10 ca TV5 liệt kê ở r2. |
| `exp-dev27-7b-full-c22-v08-r2-2f13aac.zip` | Log C2.2 r2 Dev-27 gốc của Lanh. |
| `linh-dev27-7b-c22-240f623.zip` | Log C2.2 Dev-27 gốc ở `240f623`. |
| `tv4-dev27-39f264d-s11-hien.zip` | Dev-27 gốc do Hiền chạy, gồm kết quả, runtime và bảng chấm. TV5 đã kiểm SHA và tái lập độc lập 17/27 đúng hành vi, 14/23 đúng số, 0 sai âm thầm và 9 lỗi thực thi. |
| `dev27-original-01-f7a601c-lanh.zip` và `dev27-original-02-f7a601c-lanh.zip` | Hai lượt Dev-27 gốc sau sửa trên máy Lanh. TV5 đã kiểm SHA và tái lập độc lập mỗi lượt 21/27 đúng hành vi, 17/23 đúng số, 0 sai âm thầm và 6 lỗi thực thi; quyết định từng câu trùng byte. |
| `dev27-original-01-f112091-lanh.zip` và `dev27-original-02-f112091-lanh.zip` | Hai lượt Dev-27 gốc tại `f112091` trên máy Lanh (Ollama `0.5.7`). Chấm cục bộ mỗi lượt 21/27 đúng hành vi, 17/23 đúng số, 0 sai âm thầm, 6 lỗi thực thi và 51 lượt gọi; quyết định từng câu trùng byte (`40a1cef8…`). Chờ TV5 chấm độc lập. |
| `dev27-paraphrase-c-f7a601c-lanh.zip` | Lượt C2.2 `repair` trên đủ 27 câu bộ C với cùng môi trường hai lượt Dev-27 gốc. TV5 đã kiểm SHA và chấm độc lập: 16/27 đúng hành vi, 14/23 đúng số, 2 sai âm thầm, 9 lỗi thực thi; quyết định từng câu trùng byte với Lanh. |
| `linh-set-b-7b-c22-240f623.zip` | Log C2.2 bộ B ở `240f623`. |
| `linh-set-b-7b-39f264d.zip` | C2.2 `repair` trên bộ B tại `39f264d`. TV5 đã kiểm SHA và tái lập độc lập 13/27 đúng hành vi, 10/23 đúng số và 7 sai âm thầm. |
| `exp-dev27-7b-c21-v211.zip` và `exp-dev27-b-7b-c21-v211.zip` | Log C2.1 đối chứng trên Dev-27 gốc và bộ B. |
| `tv4-b0-dev27-b-c-20261228.zip` | Log và bảng chấm B0 do Hiền chạy trên bộ B và bộ C. Bộ B đạt 2/27 đúng hành vi, bộ C đạt 1/27. Cả hai đạt 1/23 đúng số và có 8 sai âm thầm. TV3 đã kiểm SHA-256, chờ TV5 đối chiếu độc lập. |
| `exp-dev27-7b-full-c22-v08-r1.zip` và `exp-dev27-b-7b-full-c22-v08-r1.zip` | Log C2.2 r1 trên Dev-27 gốc và bộ B. |
| `linh-dev38-pdf-candidate-7b-099e726.zip` | Cả C2.1 và C2.2 trên cùng Dev-38 `pdf-candidate` tại `099e726`. |
| `linh-dev38-pdf-candidate-7b-39f264d.zip` | C2.2 `repair` trên Dev-38 `pdf-candidate` tại `39f264d`. Chấm cục bộ đúng 32/38 câu, có 5 sai âm thầm. |
| `dev38-pdf-candidate-f7a601c-lanh.zip` | C2.2 `repair` trên đủ 38 câu Dev-38 `pdf-candidate` tại `f7a601c`. Gồm runtime metadata, log, dự đoán, trace và bảng chấm theo Gold lịch sử. Kết quả cục bộ 32/38 đúng, 5 sai âm thầm, 1 lỗi thực thi. |
| `dev38-pdf-candidate-f112091-lanh.zip` | C2.2 `repair` trên đủ 38 câu Dev-38 `pdf-candidate` tại `f112091` (Ollama `0.5.7`). Gồm runtime metadata, log, dự đoán, trace và bảng chấm theo Gold lịch sử. Kết quả cục bộ 33/38 đúng hành vi, 33/38 đúng số (38/38 đúng giá trị số), 5 sai âm thầm (`D2R01, D2R03, D2R05, D2R07, D2R09`), 0 lỗi thực thi và 50 lượt gọi. Chờ TV5 chấm độc lập. |
| `linh-new-wording-utf8-240f623.zip` và `linh-new-wording-utf8-c777102.zip` | Hai lượt C2.2 trên 8 cách hỏi mới đã kiểm UTF-8. |

Probe cho thấy D414 và D418 lệch ngay phản hồi đầu dù SHA-256 request và model digest trùng. Hiền dùng Ollama `0.40.26`, Lanh dùng `0.5.7`. Hai môi trường còn khác runner và dùng VRAM. Chưa cô lập được từng yếu tố, nên chênh lệch r2 21/27 và 17/27 chưa đo được mức dao động khi chạy lại trên cùng một môi trường.

Dev-38, bộ B và Dev-27 gốc tại `39f264d` đã hoàn tất. Cổng Dev vẫn chưa khóa chạy mù. Xem [kết quả và phân công tiếp theo](../../docs/qa/phase4-dev-gate-handoff-20261227.md).

## C2.2 bộ D tại `f112091`

[ZIP kết quả](dev27-paraphrase-d-f112091-lanh.zip) · [Tệp SHA-256](dev27-paraphrase-d-f112091-lanh.zip.sha256)

SHA-256 gói kết quả là `c1da9bd486969d35b79d5362de1ea4f76bc8d10f9a9330ee225cf8171ddc294a`. ZIP chứa metadata, log mô hình, dự đoán, trace và bảng chấm cục bộ. Gold chấm cục bộ có SHA-256 `15d7f43541b4d4ee9ec28aa9d14f72ac5eba12b3279780d5fac8dd6cda0c18f5`, scorer manifest SHA-256 `d09cf986088470ea208c5e5d8b987704971f8af851392af594f3d0ee737b2ad4`.

Điểm `repair` là 19/27 đúng hành vi, 15/23 đúng số, 2 sai âm thầm, 6 lỗi thực thi và 44 lượt gọi. TV5 chờ kiểm SHA-256 và chấm độc lập. [Biên bản và đối chiếu hash đầu vào](../../docs/qa/phase4-dev-gate-handoff-20261227.md#bàn-giao-b0-và-bộ-diễn-đạt-lại-vòng-tiếp-theo)
