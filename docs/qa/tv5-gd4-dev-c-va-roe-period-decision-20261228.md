# TV5 · Chấm độc lập bộ C và quyết định nhãn kỳ ROE Dev-38

Ngày 28/12/2026. Chỉ dùng log Dev và Gold được bàn giao; không mở Test niêm phong. Hồ sơ chi tiết và bản Gold điều kiện nằm dưới `runs/tv5-audit/dev27-postfix-20261228/` (không commit).

## Bộ C: kết quả độc lập

ZIP `dev27-paraphrase-c-f7a601c-lanh.zip` khớp SHA-256 sidecar `559065493efef68080ead331a286a6e71a0077eaa8fd01f4f47dcf989bbf5f6c`. TV5 chấm lại log gốc bằng Gold Dev-27 SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6` và scorer manifest SHA-256 `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`. Hai tệp quyết định (TV5 và Lanh) trùng byte, SHA-256 `2ab2f2ede48c18cdd6081b9e13bc76524364a7df09379ba2cab27760fc6c7fb6`.

| Tập C2.2 `repair`, seed 11 | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi |
|---|---:|---:|---:|---:|
| Dev-27 gốc `f7a601c`, mỗi lượt | 21/27 | 17/23 | 0/27 | 6/27 |
| Bộ C `f7a601c` | 16/27 | 14/23 | 2/27 | 9/27 |

Giảm **5 câu đúng hành vi** và **3 câu đúng số** khi đổi cách diễn đạt. Vượt mức giảm tối đa 2 câu của [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md); cổng diễn đạt lại **không đạt**, dù hai lượt Dev-27 gốc đạt ngưỡng riêng. Bộ C đã được xem log/rà lỗi, nên không được dùng lại như bộ diễn đạt chưa lộ cho vòng sửa kế tiếp. [Phiếu TV2](tv2-gd4-ra-bo-c-20261228.md) xác định các ca parser/verifier cần sửa; TV5 không đổi Gold hay scorer để cứu điểm.

## Quyết định riêng về năm ca ROE Dev-38

TV5 **duyệt `accepted_periods=["TTM@2024-12-31", "FY2024"]` chỉ cho D2R01, D2R03, D2R05, D2R07 và D2R09**. Không coi hai nhãn này tương đương toàn cục. Cả năm câu hỏi đều đòi ROE cổ đông mẹ năm tài chính 2024, lấy LNST mẹ cả năm chia bình quân vốn mẹ tại 31/12/2023 và 31/12/2024. Trong log C2.2, từng ca có `metric=roe_ttm`, `unit=ratio`, cùng giá trị Gold trong dung sai, và năm ô đầu vào của mỗi ca cùng một hash báo cáo nguồn. Phép tính từ cùng ô nguồn kết thúc 31/12/2024 nên `FY2024` và cửa sổ bốn quý `TTM@2024-12-31` là hai cách ghi kỳ chấp nhận được **trong đúng bối cảnh này**. Đề xuất tương đương đã được ghi trong kế hoạch ngày 21/12 và phiếu TV4 trước khi TV5 duyệt.

Đây là quyết định **sau khi đã thấy kết quả Dev-38**. Vì vậy giữ nguyên Gold và bảng điểm lịch sử; báo thêm kết quả điều kiện bằng bản Gold riêng, chỉ thêm hai nhãn cho đúng năm ID, SHA-256 `490fa0c04be3cd6b517347d0745640b764757c3b4c9df3ed1583800476b257c4`. Chấm lại cùng scorer xác nhận chỉ đúng năm quyết định C2.2 `repair` đổi từ sai kỳ sang đúng; không thay giá trị, đơn vị, metric hay câu khác.

| Lượt Dev-38 `pdf-candidate` | Gold lịch sử: đúng/38, sai âm thầm | Nếu áp dụng hai nhãn: đúng/38, sai âm thầm |
|---|---:|---:|
| C2.1 `099e726` | 12, 13 | 12, 13 |
| C2.2 `099e726` | 33, 5 | 38, 0 |
| C2.2 `39f264d` | 32, 5 | 37, 0 |

Chỉ số sau điều chỉnh là **phân tích độ nhạy hậu kiểm**, không được thay âm thầm điểm chính của lần chạy cũ. Trước lượt chấm mới, TV4–TV5 phải đăng ký nhãn này trong manifest/Gold của tập tương ứng và công bố hash; mọi phương pháp phải dùng cùng quy tắc.

## Trạng thái cổng

TV2 xác nhận mốc C2.1 và B0 trên Dev-27 gốc có thể đối chứng cùng Snapshot, câu hỏi, Gold và scorer; B0 đạt 2/27 hành vi, 2/23 đúng số, 9 sai âm thầm. Tuy nhiên B0 cho bộ B/C còn thiếu; log Dev-38 mới từ `f7a601c` trở đi cũng chưa có. TV2 chưa tìm thấy lỗi bộ thực thi trong các ca đã rà; D405 là ca parser chặn kế hoạch có kỳ đầu ra ghi hai năm, còn D414 lượt Hiền bị verifier chặn vì bước lặp. Hai lượt C2.1 ngày 26/12 thiếu metadata Ollama/model digest trong ZIP, cần TV3 xác nhận nếu dùng làm đối chứng môi trường.

**Chưa khóa phiên mù.** Cần TV3 sửa nhóm lỗi, chạy lại Dev-27 và Dev-38 trên bản mã sẽ khóa; TV4 tạo bộ diễn đạt mới chưa lộ; TV3 hoặc TV4 chạy B0 trên B và bộ mới; TV5 chấm độc lập mọi log và ghi cả điểm theo Gold lịch sử lẫn chính sách kỳ đã đăng ký trước lượt chấm. Chỉ sau đó nhóm mới quyết định cổng và ký khóa.
