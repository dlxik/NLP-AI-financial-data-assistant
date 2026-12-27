# TV5 — chấm độc lập các log Dev mới ngày 27/12/2026

TV5 kiểm SHA-256 của bảy ZIP mới trong `artifacts/phase4/linh-*.zip`
với từng sidecar, rồi chấm bằng cùng `scripts/score_phase4.py` và manifest
scorer `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`.
Mọi điểm dưới đây là chế độ **repair**, seed 11; mỗi tập được báo riêng,
không gộp Dev-27, Dev-38 và diễn đạt khác thành một mẫu số.

| Tập / phiên bản | Phương pháp | Đúng hành vi | Đúng toàn bộ trong câu số | Sai âm thầm |
|---|---|---:|---:|---:|
| Dev-27 gốc, `240f623` | C2.2 | 21/27 | 17/23 | 1/27 |
| Dev-27 bộ B, `240f623` | C2.2 | 13/27 | 10/23 | 7/27 |
| Dev-38 `pdf-candidate`, `099e726` | C2.1 | 12/38 | 12/38 | 13/38 |
| Dev-38 `pdf-candidate`, `099e726` | C2.2 | 33/38 | 33/38 | 5/38 |
| Dev-38 `pdf-candidate`, `39f264d` | C2.2 | 32/38 | 32/38 | 5/38 |

Dev-27 dùng Gold/`accepted_periods` đã dùng trong [phiếu r1](tv5-gd4-r1-independent-check-20261226.md), SHA-256
`2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6`.
Dev-38 dùng Gold `pdf-candidate` do scorer dựng, SHA-256
`368efc83e0931dfadf306103ec8b451187205636a044f5324c239dcaa50e7c05`.
Điểm Dev-38 `39f264d` kém `099e726` đúng một câu D2R10: ở lượt sau
đó là lỗi thực thi, không phải kết quả số ngoài dung sai. Hai lượt khác
commit và lần suy luận; chưa thể quy riêng sự khác biệt cho sửa verifier.

Hai ZIP `linh-new-wording-utf8-240f623` và
`linh-new-wording-utf8-c777102` chứa cùng tám bản ghi câu hỏi theo ID/nội
dung/ngày hỏi (D404, D405, D411, D415, D418, D425, D426, D427), dù byte
JSON khác. TV5 chấm **tạm** theo tập con Gold Dev-27 cùng ID; mỗi lượt đạt
4/8 đúng hành vi, 2/6 đúng toàn bộ câu số và 3/8 sai âm thầm. Cùng bốn ID
sai: D405, D411, D418, D427. Kết quả này chỉ thành điểm chính thức khi
TV4 xác nhận tám cách hỏi giữ nguyên ý nghĩa/đáp án và danh sách kỳ; nó
không thay kiểm tra 27 câu diễn đạt khác đã dự kiến.

TV5 cũng kiểm gói probe D414/D418: SHA request khớp gói probe công bố,
model digest hai máy cùng `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`,
nhưng phản hồi đầu ở cả hai ca khác nhau. Bản TV3 ghi Ollama Lanh `0.5.7`,
Hiền `0.40.26`, với runner/batch/VRAM khác. Bằng chứng chứng minh hai môi
trường **không đồng nhất**, chưa cô lập được yếu tố nào tạo sai khác; do đó
không gọi chênh lệch r2 21/27 và 17/27 là độ dao động của cùng một cấu hình.

**Quyết định cổng Dev:** chưa khóa chạy mù. Bộ B mới đạt 13/27, thấp hơn
ngưỡng 19/27 trong [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md), và
thấp hơn Dev-27 gốc 8 câu; tám cách hỏi mới cũng còn 3 sai âm thầm mỗi lượt.
Cần TV3/TV4 hoàn tất bộ diễn đạt khác đã đăng ký, chạy trên môi trường
đồng nhất và đưa log/Gold được duyệt trước khi TV5 kết luận điều kiện khóa.
Log, Gold, quyết định từng job và phiếu nguồn ở `runs/tv5-audit/`, không
đưa lên Git.
