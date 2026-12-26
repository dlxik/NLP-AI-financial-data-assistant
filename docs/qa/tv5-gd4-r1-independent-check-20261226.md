# TV5: kiểm độc lập bảng đối chứng Dev-27 r1 (26/12/2026)

Linh (TV5) chấm lại bốn log `repair`, seed 11, đã được TV3 đưa lên `main` ở commit `bcdc1ea`. Cả bốn ZIP khớp tệp `.sha256` đi kèm. Đây là kiểm tra độc lập **bảng mục 13** của [báo cáo TV3](phase4-tv3-dev-experiments-20261220.md), không phải điểm của lượt r2 hay quyết định khóa chạy mù.

| Bộ câu | Phương pháp | Đúng hành vi / 27 | Đúng đáp án số / 23 | Sai âm thầm |
|---|---|---:|---:|---:|
| Dev-27 gốc | C2.1 v2.1.1 | 11 | 7 | 13 |
| Dev-27 gốc | C2.2 v0.8 r1 | 20 | 16 | 3 |
| Dev-27 B (diễn đạt khác) | C2.1 v2.1.1 | 11 | 9 | 8 |
| Dev-27 B (diễn đạt khác) | C2.2 v0.8 r1 | 9 | 8 | 9 |

Ba đại lượng được lấy từ cùng bộ chấm TV5 (`scripts/score_phase4.py`): `behavior_correct_count`, `numeric_full_correct` của 23 Gold `ok/single`, và `silent_wrong_count`. Mỗi gói có 27 dự đoán và trace; không gộp 27 câu Dev gốc với 27 câu B thành 54 câu độc lập. Bốn hàng khớp số liệu TV3 đã công bố.

## Nguồn và quy ước đã dùng

- ZIP log Dev gốc C2.1: `189b546794f891eba737caab817e78da3406ddcd999dd99f1fe52272ff403f34`; C2.2 r1: `ca94e69a611d997e14e61d4f111a9cf0b178ac46511f9ec0dad779db93f4da81`.
- ZIP log bộ B C2.1: `96d382029f6571ba1c385100ffd0ac8e404d76a66055509350a25779a62a1214`; C2.2 r1: `36c8bbfa85efc20ca9a51660ab19aba25009a228086632ae84828bde7d69c672`.
- Gold Dev gốc lấy từ `runs/phase4/tv4-v1/dev-v1.1/gold.json` (SHA-256 `8f2c47aef534c22cd9ace4a0b42d194a6e958b0fcc475ad10442bdcce8753340`), gắn danh sách `accepted_periods` của phiếu TV4 `period-review.json` (SHA-256 `7def6e88b054c1ddfab9305873986ddb59d1c970af93c9b50941c0bda947152d`). Phiếu này có thêm năm câu Dev-38; lần chấm này chỉ dùng 27 mục Dev-27.
- Gold và `accepted_periods` của bộ B lấy nguyên từ gói TV4 bàn giao (ZIP SHA-256 `aebcfdd7399c8944fefe97cbb44db95f788720303f6dfe26e64540658ce4cf99`). Hai file trong ZIP khớp hash manifest, danh sách kỳ độc lập khớp trường nhúng trong Gold ở 27/27 câu. Manifest ghi hash gói B gốc `81628b91…`; TV5 chưa nhận gói B gốc để kiểm trực tiếp hash đó.
- Hai Gold sau khi gắn kỳ có cùng nội dung và SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6`. Manifest SHA-256 của các file mã bộ chấm TV5 là `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76` ở cả bốn lượt.

Gold/nhãn kỳ của D414 và D427 vẫn ở trạng thái `pending_tv5` theo phiếu TV4; TV5 **giữ nguyên nhãn đã ghi** khi tái lập r1, chưa xem hai ca này là đã được khóa. Quyết định từng câu, Gold bàn giao và báo cáo chi tiết chỉ lưu trong `runs/tv5-audit/r1-independent-20261226/` (không commit). Chưa đủ điều kiện chạy mù: r1 vượt trần hai sai âm thầm trên Dev gốc và giảm mạnh trên bộ B. Lượt r2 phải được chấm và báo riêng bằng cùng quy ước.
