# GĐ4 · Bàn giao cổng Dev sau lượt 39f264d

Trên nhánh `main`, chạy `git pull --ff-only origin main` và xem checklist theo tên bên dưới. Khi xong một mục, đánh dấu `[x]` và ghi đường dẫn hoặc commit bàn giao. Với tệp nội bộ, chỉ ghi trạng thái đã bàn giao trong checklist.

**Trạng thái hiện tại: chưa khóa phiên mù.** TV5 đã chấm độc lập bộ C; lượt diễn đạt lại giảm 5 câu đúng hành vi so với Dev-27 gốc, vượt mức giảm tối đa 2 câu. [Phiếu TV5 ngày 28/12](tv5-gd4-dev-c-va-roe-period-decision-20261228.md).

Ngày 29/12, TV5 kiểm SHA và chấm độc lập log B0 đóng băng bộ D do Cúc gửi: **3/27 đúng hành vi, 3/23 đúng số, 7 sai âm thầm**; quyết định từng câu khớp byte. ZIP đầu vào D chưa được TV5 nhận, và hai hash câu hỏi trong manifest chưa được TV4 giải thích, nên chưa xác nhận gói 27 câu là bản cuối. TV5 cũng tái lập Dev-38 `f7a601c`: **32/38, 5 sai âm thầm** theo Gold lịch sử; **37/38, 0 sai âm thầm** theo chính sách kỳ ROE điều kiện. [Phiếu chi tiết](tv5-b0-d-dev38-independent-20261229.md).

## Kết quả đã có

Ba lượt dưới đây dùng C2.2 `repair`, `qwen2.5:7b` Q4_K_M, seed 11 và Snapshot v2.0. Dev-38 dùng nguồn `pdf-candidate`.

| Tập | Máy | Đúng hành vi | Đúng số | Sai âm thầm | Đối chiếu |
|---|---|---:|---:|---:|---|
| Dev-27 gốc | Hiền | 17/27 | 14/23 | 0/27 | TV5 đã kiểm SHA-256 ZIP `b65e72542b1521f8a7e9edc4f034a0b0a7c16a21747255111f27857a7c26f1a4` và chấm độc lập: khớp điểm cục bộ; 9 lỗi thực thi. |
| Bộ B | Lanh | 13/27 | 10/23 | 7/27 | TV5 đã kiểm SHA-256 ZIP `67d342d9c5637794673dff6e535a7b2e26684c7f46985d7581cc117ebe2b3b5e` và chấm độc lập: khớp điểm cục bộ; 7 lỗi thực thi. |
| Dev-38 | Lanh | 32/38 | 32/38 | 5/38 | TV5 đã tái lập. Mốc `099e726` đạt 33/38 và có 5 sai âm thầm. D2R10 chuyển sang lỗi thực thi. |

Ngày 28/12, Lanh chạy Dev-38 `pdf-candidate` tại `f7a601c` từ 13:07 đến 14:09 trên Ollama `0.5.7`. Theo Gold lịch sử cùng hash với các lượt trước, `repair` đạt **32/38 đúng hành vi, 32/38 đúng số, 5 sai âm thầm, 1 lỗi thực thi (D2R10)** và 57 lượt gọi. Các trạng thái đúng hành vi, sai âm thầm và thu thập khớp từng câu với `39f264d`. `first_pass` suy ra đạt 21/38 đúng hành vi, 21/38 đúng số và 4 sai âm thầm. [Gói log, runtime và SHA-256](../../artifacts/phase4/tv5-log-handoff.md).

Sau vòng sửa tại `f7a601c`, Lanh chạy Dev-27 gốc hai lượt trên cùng máy với Ollama `0.5.7`, cùng model digest, Snapshot, config và seed. Hai lượt kết thúc lúc 22:38 ngày 27/12 và 00:04 ngày 28/12. TV5 đã kiểm độc lập SHA-256 của hai ZIP (`a5b6504f09ad99fa83542e83abea6e37707ccdeca2a6c8d021e3a1dfc16f843d`, `9a15f98c844e6434556e60b7fc0e3dafc16e60adbf660adca755f93e5b92f68f`) và chấm lại log gốc với Gold khóa SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6`, scorer manifest SHA-256 `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`. Cả hai tái lập **21/27 đúng hành vi, 17/23 đúng số, 0 sai âm thầm, 6 lỗi thực thi và 51 lượt gọi**. Quyết định từng câu của hai lượt khớp byte (SHA-256 `40a1cef8fd944233d291a625c4b01ffeaca1e8f2eecdc17e3030fc5e76bd3c8f`). Sáu ca lỗi là D404, D405, D410, D411, D420 và D421. [ZIP và SHA-256 của hai lượt](../../artifacts/phase4/tv5-log-handoff.md).

Ngày 29/12, Lanh chạy lại hai lượt Dev-27 gốc và một lượt Dev-38 `pdf-candidate` tại commit `f112091` trên cùng máy (Ollama `0.5.7`, `size_vram=3441653760`, model digest `845dbda0…`, config `llm.phase4.ollama7b.json`, seed 11). Hai lượt Dev-27 gốc (kết thúc lúc 01:29 và 03:08, ZIP SHA-256 `078141e3c7db4553a6abc34eba67db414832ab31bb4927d2cf70c118d654c8c6` và `20f4b3ac310775cf13a783e43ad230ad76a1bdaba66fbce83d82bc86ea6fb454`) đều đạt **21/27 đúng hành vi, 17/23 đúng số, 0 sai âm thầm, 6 lỗi thực thi và 51 lượt gọi**; quyết định từng câu khớp byte (`40a1cef8fd944233d291a625c4b01ffeaca1e8f2eecdc17e3030fc5e76bd3c8f`, cùng 6 ca lỗi D404, D405, D410, D411, D420, D421). Lượt Dev-38 `pdf-candidate` (kết thúc lúc 04:12, ZIP SHA-256 `e3f83b5324954e2a7d1edf671489c76edc02a6c647b3fff93bffb7cb6993b5e5`) đạt **33/38 đúng hành vi, 33/38 đúng số, 5 sai âm thầm (`D2R01, D2R03, D2R05, D2R07, D2R09`), 0 lỗi thực thi và 50 lượt gọi** (`first_pass` suy ra: 24/38 đúng hành vi, 24/38 đúng số, 5 sai âm thầm). [ZIP và SHA-256 của ba lượt `f112091`](../../artifacts/phase4/tv5-log-handoff.md).

Đối chiếu cùng 27 câu, cùng Gold và scorer với C2.1 `repair`, seed 11: C2.1 đạt **11/27 đúng hành vi, 7/23 đúng số, 13 sai âm thầm**; C2.2 sau sửa hơn **10 câu đúng hành vi, 10 câu đúng số ròng** và giảm 13 sai âm thầm. Theo ID, C2.2 lấy lại 11 câu đúng số (D401, D403, D406, D412, D414, D415, D416, D417, D418, D422, D427), song D405 từ đúng số ở C2.1 chuyển thành lỗi thực thi. Đây là cải thiện tổng thể, không phải cải thiện từng ca. Hồ sơ chấm chi tiết lưu nội bộ ở `runs/tv5-audit/dev27-postfix-20261228/`; Gold/log không đưa lên repo công khai.

Dev-27 của Hiền có 9 lỗi thực thi (D405, D411, D414, D415, D417, D418, D420, D421, D427). D425 là ca chưa đạt còn lại. `first_pass` suy ra đạt 11/27 đúng hành vi, 9/23 đúng số và 0 sai âm thầm. [Gói kết quả và SHA-256](../../artifacts/phase4/tv5-log-handoff.md).

## Yêu cầu về 27 câu diễn đạt lại

Bộ B đã chạy đủ 27 câu trên máy Lanh. Hiền xác nhận lượt 27 câu diễn đạt lại tiếp theo dùng **`dev27-c-private.zip`**, SHA-256 `ed4edd12100021efca7330450875785b3c10f8371f83422bfe1f7314002f0823`. Báo điểm riêng với Bộ B và hai lượt thử 8 cách hỏi. Hiền bàn giao gói câu qua kênh nội bộ cho máy chạy đã thống nhất.

Lanh chạy bộ C xong lúc **01:29 ngày 28/12** tại `f7a601c`. ZIP đầu vào khớp SHA-256 đã đăng ký, có đủ 27 ID và Gold bên trong khớp `dev27-original.zip`. Runtime metadata ghi cùng Ollama `0.5.7`, model digest và `size_vram=3441653760` như hai lượt gốc. Config, Snapshot và Gold đối chiếu cũng khớp hash.

| Lượt chấm cục bộ bộ C | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi | Lượt gọi |
|---|---:|---:|---:|---:|---:|
| `repair` | 16/27 | 14/23 | 2/27 | 9 | 51 |
| `first_pass` suy ra | 12/27 | 10/23 | 2/27 |  |  |

Điểm `repair` giảm **5 câu đúng hành vi** và **3 câu đúng số** so với cả hai lượt gốc. Chênh lệch giữa hai lượt gốc là 0 câu. Mức giảm của bộ C vượt tiêu chí giảm rõ trong kế hoạch vòng 2. [Ba gói kết quả kèm runtime metadata và SHA-256](../../artifacts/phase4/tv5-log-handoff.md).

Lanh và Hiền chốt một máy hoặc một môi trường tương đương đã kiểm trước khi chạy. Ghi commit, SHA-256 của input/Snapshot/config, phiên bản Ollama, model digest, CPU/GPU, runner, context, seed, timeout và số lượt gọi tối đa. Máy Hiền ghi Ollama `0.40.26`, runner `llamacpp`, `size_vram=0` và context 8.192. Các lượt trước trên hai máy đã có khác biệt runtime và phản hồi đầu dù cùng model digest.

Gói gửi Linh gồm `eval_summary`, log mô hình, predictions, per-step traces và runtime metadata, kèm `.zip.sha256`. Hiền chuyển Gold và dữ liệu niêm phong theo kênh nội bộ.

## Checklist theo người

### Lanh · TV3 · Mô hình và verifier

- [x] Chạy Dev-38 tại `f7a601c` và lưu bảng chấm theo Gold lịch sử. Xác nhận hai lượt C2.1 ngày 26/12 dùng Ollama `0.5.7` và cùng model digest qua [đối chiếu log máy chủ](phase4-tv3-dev-experiments-20261220.md#133-xác-nhận-bổ-sung-runtime-của-hai-lượt-c21).
- [x] Rà bước sai đầu tiên của 9 lỗi thực thi và D425. Xem bảng bên dưới và phần ca cần Cúc đối chiếu.
- [x] Sửa một vòng theo nhóm lỗi. Hướng dẫn sửa riêng nhãn kỳ, giữ kế hoạch cho lần sửa đầu và bắt trường hợp hỏi lại về phạm vi ROE mà đổi năm thành quý.
- [x] Chạy Dev-27 gốc hai lượt trên máy Lanh. ZIP + SHA-256 và metadata từng lượt đã có trong gói bàn giao TV5.
- [x] Chạy đủ 27 câu bộ C trên máy Lanh. ZIP kết quả, runtime metadata và SHA-256 đã có trong gói bàn giao TV5.

### Hiền · TV4 · Bộ câu và phiên mù

- [x] Xác nhận tên ZIP và SHA-256 của 27 câu diễn đạt lại với Lanh. Đối chiếu ý nghĩa, đáp án và `accepted_periods`, rồi gửi Gold và nhãn kỳ cho Linh qua kênh nội bộ. — *TV4 xác nhận 27/12: gói Bộ B đã chạy là `dev27-b-private.zip` (SHA-256 `81628b91e8743e0f059cc261907079418246ce3097028fde1996e0227365bf13`); bộ 27 câu diễn đạt mới giữ riêng là `dev27-c-private.zip` (SHA-256 `ed4edd12100021efca7330450875785b3c10f8371f83422bfe1f7314002f0823`). Cả hai dùng cùng Gold và `accepted_periods` với `dev27-original.zip` (`e31d9672…`, gồm `D414=['FY2025']`, `D427=['FY2023']` TV5 đã duyệt tại `c777102`). Đồng thời xác nhận 8 cách hỏi mới trong `linh-new-wording-utf8-*` (`D404, D405, D411, D415, D418, D425, D426, D427`) giữ nguyên ý nghĩa, đơn vị, đáp án Gold và `accepted_periods` của 8 ID gốc để TV5 chốt điểm 4/8. Gold và nhãn kỳ bàn giao TV5 qua kênh nội bộ.*
- [x] Bàn giao `dev27-c-private.zip` qua kênh nội bộ. Lanh đã kiểm SHA-256 và chạy trên cùng máy và cấu hình của hai lượt Dev-27 gốc.
- [x] Sau khi có nguồn của Chi và phiếu nhãn độc lập của Linh, đối chiếu nhãn 36 câu giữ riêng và ghi các bất đồng còn mở. — *TV4–TV5 đã đối chiếu khớp 36/36 nhãn và 30/30 đáp án số; không còn bất đồng nhãn mở (`H416` đã chốt `accepted_with_evidence`, `H432` gắn cờ `source_unverified` cho 2 ô CTG FY2022 và giữ chấm có điều kiện theo Snapshot/Gold khóa, khớp `19ecbf7`). Hồ sơ xác nhận cập nhật nội bộ ngày 27/12; phiên mù vẫn chưa khóa cho tới khi đủ chữ ký 5 người.*

### Linh · TV5 · Chấm và kiểm định

- [x] Kiểm SHA-256 và chấm độc lập Dev-27 gốc của Hiền và Bộ B tại `39f264d`. Cả hai khớp điểm cục bộ ở bảng trên; dùng Gold SHA-256 `2f0d8453afea08bb0852e017078068b747c671b52daa5699fce70dea3b6970e6` và scorer manifest SHA-256 `d92f39053a9b92f5d8301aa401ab382d9a3435d462b508195778616ce710ac76`; mẫu số 27 câu, 23 câu số. Phiếu chi tiết ở `runs/tv5-audit/dev27-postfix-20261228/` (nội bộ).
- [x] Kiểm SHA-256 và chấm độc lập hai lượt `f7a601c` của Lanh; so từng câu với C2.1 trên cùng Gold/scorer. Số liệu và ngoại lệ D405 ghi ở phần Kết quả đã có.
- [x] Kiểm SHA-256 và chấm độc lập đủ 27 câu bộ C trên cùng Gold/scorer; xác nhận 16/27 đúng hành vi, 14/23 đúng số, 2 sai âm thầm, 9 lỗi thực thi. [Phiếu TV5 ngày 28/12](tv5-gd4-dev-c-va-roe-period-decision-20261228.md).
- [x] Xác nhận TV2 đã đối chiếu mốc C2.1/B0 trên Dev-27 gốc cùng nguồn và quy tắc; duyệt nhãn kỳ ROE Dev-38 cho đúng 5 ID, báo song song điểm lịch sử và điểm điều kiện.
- [ ] Nhận điểm B0 trên bộ B và bộ diễn đạt mới; chấm log Dev-38 từ bản mã mới; quyết định cổng chung sau vòng sửa và bộ câu chưa lộ.

### Cúc · TV2 · Bộ thực thi và đối chứng

- [x] Xác nhận mốc C2.1 và B0 trên cùng nguồn và quy tắc chấm. Gửi số liệu đối chứng cho Linh. — *Dev-27 gốc: B0 2/27 đúng hành vi, 2/23 đúng số, 9 sai âm thầm; C2.1 11/27, 7/23, 13. B0 trên bộ B và bộ C chờ máy giữ gói câu hỏi chạy. [Phiếu TV2 ngày 28/12](tv2-gd4-moc-c21-b0-20261228.md).*
- [x] Rà trace thuộc bộ thực thi khi Lanh bàn giao. Trả lại kết luận và ca tái lập cho Lanh. — *Không tìm thấy lỗi bộ thực thi. Hai ca cần Lanh xem: D405 (parser chặn vì nhãn kỳ đầu ra) và D414 lượt Hiền (verifier chặn nhầm vì bước lặp). [Mục 4 của phiếu TV2](tv2-gd4-moc-c21-b0-20261228.md).*
- [x] Rà 9 lỗi thực thi của bộ C và các cụm từ trong verifier trùng câu Dev. — *Không có lỗi bộ thực thi. Bốn ca D405, D410, D416, D425 đúng nội dung nhưng hỏng hình thức. Verifier vẫn chặn nhầm và bỏ lọt khi đổi cách hỏi. [Phiếu TV2 rà bộ C](tv2-gd4-ra-bo-c-20261228.md).*

### Chi · TV1 · Dữ liệu và nguồn

- [x] Xác nhận hash Snapshot dùng cho đối chứng. Gửi manifest và trạng thái hồ sơ 52 báo cáo cho Hiền và Linh. | Đối chứng Dev (bảng trên): **Snapshot v2.0** (`data/reference/snapshot_v2.0_manifest.json`, SHA-256 `1bf32fe1...`; data hashes: `fact_financials_vn30_v2.0.csv` rows=9578 sha256=`9e299c28...`, `fact_financials_wide_v2.0.csv` rows=868 sha256=`99fd77b1...`, source v1.0 sha256=`f883d64e...`). Snapshot v3.0 local manifest: `data/snapshots/v3.0/manifest_v3.0.json` SHA-256 `c0b85a81...`. Hồ sơ 52 báo cáo (TV1/TV4 handoff, nội bộ gitignored): 52/52 `source_report_id` verified, 38 PDF unique có hash, 0 `source_unverified` ở mức report; manifest/index tại `runs/phase4/tv4-v1/handoff/tv1-52-reports/`.
- [x] Bổ sung nguồn còn thiếu hoặc ghi lý do `source_unverified`. Xác nhận các ô ngoại lệ còn mở nếu có. | Không bổ sung nguồn mới vào snapshot khóa. 2 ô CTG FY2022 (`92133805d28a8e03` net_income_parent, `99d7c77684a919cf` net_income_total) = `source_unverified (version/source mismatch)` (snapshot khớp cột so sánh 2022 trong BCTC 2023, không khớp BCTC gốc 2022); Linh (TV5) đã xác nhận H416/H432 chấm theo Snapshot/Gold khóa, không sửa. 3 ô STB đã chốt (2 NCI = convention "-"=0; 1 net_income_parent FY2023 = accepted proxy TM24 p.70). 6 ô `total_liabilities` ngân hàng thiếu trong snapshot khóa (HDB 2022/2023, VPB 2023/2024, MBB 2024/2025) = giới hạn ETL/catalog, cần quyết định TV1+TV2+TV5 ở snapshot phiên bản mới. CSV locator bản gửi Linh: `runs/tv5-audit/chi-batches-20261225-audit-v3-locator-filled.csv` (SHA-256 `443ed34b...`, sửa encoding/note; bản cũ `1a932ac5...` superseded).

## Rà bước sai đầu tiên của Dev-27 tại 39f264d

Đối chiếu lần sinh đầu của mỗi câu với trace các lần sửa và quyết định của scorer. Chín câu mang nhãn `execution_error` đều bị chặn trước khi xác nhận được kế hoạch để thực thi. [ZIP và SHA-256 của Hiền](../../artifacts/phase4/tv5-log-handoff.md).

| Ca | Bước sai đầu tiên | Kết quả sau các lần sửa |
|---|---|---|
| D405 | Verifier tại Q7. Nhánh LNST hợp nhất không nối vào kết quả tỷ trọng. | Hai lần sửa chèn hằng `1`, rồi `100` vào `operands`. |
| D411 | Parser tại Q5. `subtract` thiếu đủ hai tham chiếu bước. Kế hoạch đã lẫn số dư `nci` với phần LNST. | Verifier chặn `nci` dùng thay LNST tại Q3/Q4. |
| D414 | Verifier tại Q9. Q3/Q4 nằm ngoài nhánh kết quả và kế hoạch chưa biểu diễn đúng ROE trừ ROA theo cùng cơ sở bình quân. | Hai lần sửa còn bước rời nhánh kết quả. |
| D415 | Parser tại Q1. Dùng `2024` cho kỳ tra cứu. | Lặp nhãn thiếu loại kỳ trong cả ba lần. Công thức dùng số dư cuối năm cần được giữ khi sửa kế hoạch. |
| D417 | Parser tại Q4. Dùng hằng `1` làm tham chiếu bước. | Sau lỗi nhãn `2025`, kế hoạch còn dùng cùng toán hạng hai lần. |
| D418 | Parser tại Q1. Dùng `2023` cho kỳ tra cứu. | Lặp nhãn thiếu loại kỳ trong cả ba lần. |
| D420 | Kế hoạch chọn `total_assets` tại Q1/Q2 cho biến động vốn chủ. Parser chặn tiếp ở Q4 vì kỳ `2025`. | Hai lần sửa còn giữ nhánh tài sản và phép chia, trong khi câu hỏi cần phần chênh lệch VND. |
| D421 | Kế hoạch lấy một số dư `nci` trừ LNST hợp nhất tại Q3. Verifier chặn vì thiếu LNST thuộc cổ đông không kiểm soát. | Chưa nối đúng `nci cuối − nci đầu` và `npat − npat_parent` vào phép trừ cuối. |
| D425 | Kế hoạch hỏi lại đúng phạm vi ROE và giữ mã GVR, nhưng đặt `period=2024Q4` cho câu chỉ nêu năm 2024. | Scorer yêu cầu `FY2024`. Vòng sửa bổ sung `clarify_period_mismatch` để yêu cầu giữ kỳ năm. |
| D427 | Verifier tại Q10. Q1/Q2 nằm ngoài nhánh kết quả. | Lần 2 sai phạm vi LNST/vốn. Lần 3 còn bước rời nhánh và sai đơn vị `times`. |

**Ca đề nghị Cúc kiểm tra đối chứng.** D414/D415/D427 kiểm cách bộ thực thi nhận kế hoạch hợp lệ cho phạm vi ROE, cơ sở bình quân hoặc cuối năm và đơn vị `pp`/`times`. D420/D421 kiểm truy vết `equity_total`/`nci` và phép trừ cuối theo VND. Kiểm thử ngoại tuyến đã chạy cả 27 kế hoạch Gold trên Snapshot v2.0 và đạt. Trace lượt Hiền xác định lỗi ở khâu lập hoặc kiểm kế hoạch. Bảng trên là đầu mối để Cúc đối chiếu công thức và dấu vết nguồn.

**Phạm vi vòng sửa.** Parser vẫn yêu cầu loại kỳ rõ ràng. Lần sửa đầu cho lỗi kỳ giữ lại JSON trước để mô hình sửa nhãn, lần lặp lỗi tiếp tục lập lại kế hoạch. Verifier giữ việc hỏi lại về phạm vi ROE và nhắc dùng kỳ FY nếu câu chỉ nêu một năm. Phép phát lại ngoại tuyến xác nhận D425 được phát hiện và ba ca D415/D418/D420 có hướng dẫn sửa nhãn cụ thể. Kiểm thử nhanh D425 trên máy Lanh trả `needs_clarification`, `FY2024` và hai lựa chọn ROE sau một lượt gọi.

## Lệnh chạy trên máy đã thống nhất

Chạy từ gốc repo, ở cùng commit đã sửa cho cả ba lượt. Kiểm SHA-256 của gói đầu vào và model digest trước khi chạy. Dùng cùng config `llm.phase4.ollama7b.json` trên cả ba lượt. Thư mục đầu ra phải mới.

```powershell
$runArgs = @(
    '--facts', 'data/snapshots/v2.0/fact_financials_vn30_v2.0.csv',
    '--wide-csv', 'data/snapshots/v2.0/fact_financials_wide_v2.0.csv',
    '--config', 'configs/llm.phase4.ollama7b.json',
    '--methods', 'C2.2', '--modes', 'repair', '--seeds', '11',
    '--timeout', '600', '--repair-max-calls', '3'
)
python -u scripts/run_phase4_c22_eval.py @runArgs --dev-zip runs/phase4/dev-27-v1.1.zip --out-dir runs/phase4/period-repair-dev27-01
python -u scripts/run_phase4_c22_eval.py @runArgs --dev-zip runs/phase4/dev-27-v1.1.zip --out-dir runs/phase4/period-repair-dev27-02
```

Chấm mỗi lượt với `scripts/score_phase4.py --dev-run <thư-mục-kết-quả> --dev-zip runs/phase4/dev27-original.zip --out <thư-mục-chấm-mới-dưới-runs>`. Khi tới bước đối chứng diễn đạt lại theo kế hoạch, dùng cùng lệnh chạy với `--dev-zip runs/phase4/dev27-c-private.zip` và `--out-dir runs/phase4/period-repair-dev27-c`.

## Rà ngoại tuyến sau bộ C

- D405 vẫn báo lỗi khi `output_period` có hai năm. Thông báo chỉ nêu kỳ cuối `FY2025` để sửa tường minh. Khi sửa kỳ để phát lại, cả ba kế hoạch đã lưu của D405 cho đúng kết quả. Kiểm thử giữ rào chặn kế hoạch dùng số dư `nci` cho câu chỉ hỏi về LNST.
- D410 và D416 bỏ được bước tên `output_step` khi không có tham chiếu tới bước đó và trường `output_step` đã chọn bước thật. D425 bổ sung metric cho phép hỏi lại khi đúng hai lựa chọn ROE. Ba kế hoạch đã lưu cho kết quả đúng khi phát lại bằng câu hỏi bộ C.
- Verifier phân biệt cơ sở mẫu số ROE/ROA, đơn vị tỷ lệ và số lần, phạm vi ROE, và hai thành phần LNST/số dư NCI. Probe trên 32 cách hỏi vòng 2 chấp nhận mọi kế hoạch chuẩn và chặn mọi kế hoạch sai mẫu đã đăng ký trong script. Kết quả trên bộ probe đã biết dùng để kiểm hồi quy.
- [x] Cúc rà độc lập 27 kế hoạch chuẩn bằng `python -m pytest tests/c22/test_c22_dev27_gold_plans.py::test_dev27_all_gold_plans_pass_on_snapshot_v2`. — *27/27 đạt tại `61673b7` với câu gốc, bộ B và bộ C. Ba sửa nhỏ ở verifier đã gộp. Cúc kiểm lại và xác nhận `f112091` ngày 29/12: 81/81 đạt, kế hoạch sai của D415 bộ C bị chặn. [Phiếu TV2, mục 6](tv2-gd4-ra-ban-sua-72c7426-20261228.md#6-xác-nhận-trên-f112091-29122026).*

## Bàn giao B0 và bộ diễn đạt lại vòng tiếp theo

TV3 đã kiểm SHA-256 gói `tv4-b0-dev27-b-c-20261228.zip` (`4235d8512873f6c304732d54f0d6bb43b5f39f598121994a5bbb2af32d789088`). Bảng chấm của Hiền dùng cùng Gold Dev-27 và `accepted_periods`. Linh có thể lấy gói kết quả và tệp SHA-256 từ [danh sách bàn giao](../../artifacts/phase4/tv5-log-handoff.md) để kiểm độc lập.

| Tập B0 | Đúng hành vi | Đúng số | Sai âm thầm |
|---|---:|---:|---:|
| Bộ B | 2/27 (D402, D426) | 1/23 | 8/27 |
| Bộ C | 1/27 (D401) | 1/23 | 8/27 |

Ngày 29/12, Lanh chạy đủ 27 câu bộ D trên `f112091` với C2.2 `repair`, Qwen2.5 7B Q4_K_M, Ollama `0.5.7`, seed 11, context 8.192 và tối đa ba lượt gọi mỗi câu. Snapshot, cấu hình và model digest khớp hai lượt Dev-27 gốc. Chạy mô hình từ 12:11 đến 13:50, chấm cục bộ và đóng ZIP lúc 13:51. [Gói kết quả và SHA-256](../../artifacts/phase4/tv5-log-handoff.md#c22-bộ-d-tại-f112091)

| C2.2 bộ D | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi | Lượt gọi |
| --- | ---: | ---: | ---: | ---: | ---: |
| `repair` | 19/27 | 15/23 | 2/27 | 6 | 44 |
| `first_pass` suy ra | 16/27 | 13/23 | 1/27 | — | — |

Hai ca sai âm thầm của `repair` là D403 và D415, đều có giá trị ngoài dung sai. So với mỗi lượt Dev-27 gốc cùng commit, bộ D giảm 2 câu đúng hành vi và 2 câu đúng số. Mức giảm hành vi bằng ngưỡng tối đa theo kế hoạch vòng 2. Đây là điểm chấm cục bộ, chờ TV5 chấm độc lập. [Tiêu chí cổng](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev)

ZIP đầu vào `dev27-d-private.zip` khớp SHA-256 đã công bố `a3bfab98869cbe2a0f1f724534b573d10659b97665aa65940143839c58bd64ef`. Hash byte thực tế của `questions.for-runner.json` là `1abf89b53d2839da26c28382f00ce4fdcbd4d758cba4824f76792657efa5f7d8`, khớp trường `questions_sha256` và đầu vào B0 đã ghi. Trường lồng `sha256["questions.for-runner.json"]` ghi `9f14555960fdd21d958e537185e52e7de836a67f8722977ba30f0c6c0a0f7d3a`. **TV4 đã xác nhận ngày 29/12:** `1abf89b5…` là 27 câu bản cuối của bộ D; `9f145559…` là hash `questions.for-runner.json` của `dev27-original.zip` bị kế thừa lại trong trường lồng khi đóng gói, không đóng gói lại để giữ nguyên hash ZIP `a3bfab98…`. Gold trong ZIP D khớp nội dung Gold Dev-27 dùng để chấm cục bộ. [Phiếu đối chiếu TV5](tv5-b0-d-dev38-independent-20261229.md)

Nếu nhóm chọn B0 cho phiên mù, TV4 xác nhận dùng bản đóng băng `b0-1.2.zip`, SHA-256 `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`. Cúc chuyển ZIP cho Hiền kiểm hash trước khi khóa.

## Điều kiện quyết định

**Chưa khóa phiên mù.** Hai lượt Dev-27 gốc, Dev-38 và bộ D đã chạy và chấm cục bộ trên `f112091`. TV5 cần kiểm SHA-256, chấm độc lập các lượt mới và báo song song điểm Dev-38 theo Gold lịch sử và chính sách kỳ ROE đã đăng ký. TV4 cần xác nhận hash câu hỏi bộ D. Cả nhóm ký khi đủ bằng chứng và xác nhận nguồn, rồi Hiền và Linh lập hồ sơ khóa với hash Gold và scorer.

[Kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev) · [Phiếu TV5 ngày 27/12](tv5-gd4-new-dev-independent-check-20261227.md) · [Quy trình TV4](tv4-gd4-chay-mu.md)
