# TV5 · Kiểm độc lập B0 bộ D và Dev-38 `f7a601c`

Ngày 29/12/2026. Đây là kiểm tra log Dev, chưa mở Test niêm phong. ZIP/log, Gold và quyết định từng câu lưu nội bộ dưới `runs/tv5-audit/b0-frozen-d-20261229/` và `runs/tv5-audit/dev38-f7a601c-20261229/`.

## B0 đóng băng trên bộ D

Nhận `tv2-b0-frozen-d-20261229.zip` từ TV2. SHA-256 thực tế `c40c6fbeb2debc2eba821bf9b640118bac35fcd95dfaf209947cdf6835eb3d3e`, khớp chuỗi TV2 công bố. Log ghi gói B0 đóng băng SHA-256 `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`, Snapshot facts SHA-256 `9e299c28f7fccb73a552b8885887cb146b240e29cff721d0b3b6b34dfcc1765e`, hash byte câu hỏi đưa vào runner `1abf89b53d2839da26c28382f00ce4fdcbd4d758cba4824f76792657efa5f7d8`.

TV5 chấm lại 27 predictions bằng Gold Dev-27 đã duyệt SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6`, scorer manifest SHA-256 `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`. Kết quả **3/27 đúng hành vi, 3/23 đúng số, 7/27 sai âm thầm**; tệp `decisions.jsonl` TV5 trùng byte với bản TV2, SHA-256 `4826f0f40a3d328a52e4aaf23f8c0a037bba5a9d509c2cac5b9cf3d3e09d87fb`. Gold/scorer byte hash trong máy TV2 khác bản TV5; quyết định từng câu không khác. Bộ B0 không gọi mô hình.

**Giới hạn xác thực:** ZIP TV2 chỉ chứa log/score, không chứa bộ câu D, manifest của bộ D hay Gold D. TV2 báo `questions_sha256=1abf89b5…` trong manifest nhưng `sha256["questions.for-runner.json"]=9f145559…`. TV5 chưa có ZIP D để tự băm và xác định hai hash chỉ các bản nào. Vì vậy điểm trên là **điểm tái lập từ log đã nhận**, chưa xác nhận 27 câu đầu vào là bản D cuối. TV4 cần xác nhận bằng hash raw `questions.for-runner.json` của ZIP D cuối, giải thích `9f145559…` và ghi chú bất nhất vào hồ sơ; không cần tự ý thay nội dung câu hoặc điểm lịch sử. Chưa dùng kết quả này để khóa phiên mù.

## Dev-38 từ commit `f7a601c`

ZIP `dev38-pdf-candidate-f7a601c-lanh.zip` trên main khớp sidecar SHA-256 `85f5c1577f075d921424f8bac71bf4bb8b6831c01ff42fefb69e3a392fd5339e`. TV5 chấm độc lập log `C2.2/repair`, seed 11, với scorer trên:

| Chính sách kỳ | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi |
|---|---:|---:|---:|---:|
| Gold lịch sử, hash `368efc83…` | 32/38 | 32/38 | 5/38 | 1/38 |
| Bản kỳ ROE đã duyệt riêng cho 5 ID, hash `490fa0c0…` | 37/38 | 37/38 | 0/38 | 1/38 |

Tệp quyết định theo Gold lịch sử trùng byte với TV3 (SHA-256 `a20a8dbddb442ca4c490e50c393a8a15ff79fd7014da4616c6216ef7e3f246f8`). Điểm theo hai nhãn là phân tích điều kiện/hậu kiểm đã giải thích trong [phiếu TV5 về kỳ ROE](tv5-gd4-dev-c-va-roe-period-decision-20261228.md); không thay âm thầm bảng điểm cũ. Lượt này chạy ở `f7a601c`, **không phải** bản sửa mới `f112091` dự định khóa. Cần Dev-38 trên đúng bản mã sẽ khóa để đánh giá hồi quy cuối.
