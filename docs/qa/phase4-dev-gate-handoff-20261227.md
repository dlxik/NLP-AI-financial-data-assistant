# GĐ4 · Bàn giao cổng Dev sau lượt 39f264d

Trên nhánh `main`, chạy `git pull --ff-only origin main` và xem checklist theo tên bên dưới. Khi xong một mục, đánh dấu `[x]` và ghi đường dẫn hoặc commit bàn giao. Với tệp nội bộ, chỉ ghi trạng thái đã bàn giao trong checklist.

**Trạng thái hiện tại: chưa khóa phiên mù.** Lanh rà lỗi Dev-27, Hiền xác nhận bộ diễn đạt lại, Linh chấm độc lập và Chi xác nhận nguồn có thể làm song song. Cúc đối chiếu mốc C2.1/B0 và hỗ trợ khi Lanh có trace cần rà.

## Kết quả đã có

Ba lượt dưới đây dùng C2.2 `repair`, `qwen2.5:7b` Q4_K_M, seed 11 và Snapshot v2.0. Dev-38 dùng nguồn `pdf-candidate`.

| Tập | Máy | Đúng hành vi | Đúng số | Sai âm thầm | Đối chiếu |
|---|---|---:|---:|---:|---|
| Dev-27 gốc | Hiền | 17/27 | 14/23 | 0/27 | SHA-256 của ZIP khớp. TV3 chấm lại với `dev27-original.zip` và tái lập quyết định từng câu. Chờ TV5 chấm độc lập. |
| Bộ B | Lanh | 13/27 | 10/23 | 7/27 | Bằng mốc `240f623` theo cả ba chỉ số khi dùng cùng Gold. Chờ TV5 chấm độc lập lượt `39f264d`. |
| Dev-38 | Lanh | 32/38 | 32/38 | 5/38 | TV5 đã tái lập. Mốc `099e726` đạt 33/38 và có 5 sai âm thầm. D2R10 chuyển sang lỗi thực thi. |

Dev-27 của Hiền có 9 lỗi thực thi (D405, D411, D414, D415, D417, D418, D420, D421, D427). D425 là ca chưa đạt còn lại. `first_pass` suy ra đạt 11/27 đúng hành vi, 9/23 đúng số và 0 sai âm thầm. [Gói kết quả và SHA-256](../../artifacts/phase4/tv5-log-handoff.md).

## Yêu cầu về 27 câu diễn đạt lại

Bộ B đã chạy đủ 27 câu trên máy Lanh. Việc cần phối hợp là xác nhận với Hiền **ZIP đầu vào và SHA-256 của đúng 27 câu diễn đạt lại đã đăng ký**, kèm Gold và `accepted_periods` để Linh kiểm. Nếu SHA-256 trùng gói Bộ B đã chạy, lượt được yêu cầu là chạy lại chính Bộ B trên môi trường thống nhất. Nếu là gói khác, ghi rõ tên, hash và báo điểm riêng. Hai lượt thử 8 cách hỏi đã chấm tạm chỉ là bằng chứng bổ sung.

Lanh và Hiền chốt một máy hoặc một môi trường tương đương đã kiểm trước khi chạy. Ghi commit, SHA-256 của input/Snapshot/config, phiên bản Ollama, model digest, CPU/GPU, runner, context, seed, timeout và số lượt gọi tối đa. Máy Hiền ghi Ollama `0.40.26`, runner `llamacpp`, `size_vram=0` và context 8.192. Các lượt trước trên hai máy đã có khác biệt runtime và phản hồi đầu dù cùng model digest.

Gói gửi Linh gồm `eval_summary`, log mô hình, predictions, per-step traces và runtime metadata, kèm `.zip.sha256`. Hiền chuyển Gold và dữ liệu niêm phong theo kênh nội bộ.

## Checklist theo người

### Lanh · TV3 · Mô hình và verifier

- [ ] Rà bước sai đầu tiên của 9 lỗi thực thi và D425. Ghi nhóm lỗi, trích trace liên quan và gửi Cúc các ca cần đối chiếu bộ thực thi.
- [ ] Sửa một vòng theo nhóm lỗi. Ghi commit sửa, chốt môi trường với Hiền rồi chạy Dev-27 gốc hai lượt trên môi trường đó. Gửi Linh ZIP + SHA-256 và metadata từng lượt.
- [ ] Phối hợp Hiền chạy đủ 27 câu diễn đạt lại theo điều kiện bên dưới. Bàn giao ZIP + SHA-256 cho Linh.

### Hiền · TV4 · Bộ câu và phiên mù

- [x] Xác nhận tên ZIP và SHA-256 của 27 câu diễn đạt lại với Lanh. Đối chiếu ý nghĩa, đáp án và `accepted_periods`, rồi gửi Gold và nhãn kỳ cho Linh qua kênh nội bộ. — *TV4 xác nhận 27/12: gói Bộ B đã chạy là `dev27-b-private.zip` (SHA-256 `81628b91e8743e0f059cc261907079418246ce3097028fde1996e0227365bf13`); bộ 27 câu diễn đạt mới giữ riêng là `dev27-c-private.zip` (SHA-256 `ed4edd12100021efca7330450875785b3c10f8371f83422bfe1f7314002f0823`). Cả hai dùng cùng Gold và `accepted_periods` với `dev27-original.zip` (`e31d9672…`, gồm `D414=['FY2025']`, `D427=['FY2023']` TV5 đã duyệt tại `c777102`). Đồng thời xác nhận 8 cách hỏi mới trong `linh-new-wording-utf8-*` (`D404, D405, D411, D415, D418, D425, D426, D427`) giữ nguyên ý nghĩa, đơn vị, đáp án Gold và `accepted_periods` của 8 ID gốc để TV5 chốt điểm 4/8. Gold và nhãn kỳ bàn giao TV5 qua kênh nội bộ.*
- [ ] Chốt máy chạy và thông số runtime với Lanh. Nếu Hiền vận hành lượt diễn đạt lại, đóng gói ZIP + SHA-256 và gửi Linh. — *(Đang chờ Lanh chốt một máy/môi trường thống nhất sau vòng sửa lỗi; máy Hiền đã ghi nhận Ollama `0.40.26`, `llamacpp`, `size_vram=0`, `ctx=8192`.)*
- [x] Sau khi có nguồn của Chi và phiếu nhãn độc lập của Linh, đối chiếu nhãn 36 câu giữ riêng và ghi các bất đồng còn mở. — *TV4–TV5 đã đối chiếu khớp 36/36 nhãn và 30/30 đáp án số; không còn bất đồng nhãn mở (`H416` đã chốt `accepted_with_evidence`, `H432` gắn cờ `source_unverified` cho 2 ô CTG FY2022 và giữ chấm có điều kiện theo Snapshot/Gold khóa, khớp `19ecbf7`). Hồ sơ xác nhận cập nhật nội bộ ngày 27/12; phiên mù vẫn chưa khóa cho tới khi đủ chữ ký 5 người.*

### Linh · TV5 · Chấm và kiểm định

- [ ] Kiểm SHA-256 và chấm độc lập Dev-27 gốc của Hiền và Bộ B tại `39f264d` bằng Gold và scorer đã duyệt cho từng tập. Ghi mẫu số, hash Gold/scorer và kết quả vào phiếu đối chiếu.
- [ ] Xác nhận nhãn bộ diễn đạt lại với Hiền. Chấm các lượt mới của Lanh và Hiền, đối chiếu với mốc C2.1/B0 rồi cập nhật phiếu cổng Dev.

### Cúc · TV2 · Bộ thực thi và đối chứng

- [ ] Xác nhận mốc C2.1 và B0 trên cùng nguồn và quy tắc chấm. Gửi số liệu đối chứng cho Linh.
- [ ] Rà trace thuộc bộ thực thi khi Lanh bàn giao. Trả lại kết luận và ca tái lập cho Lanh.

### Chi · TV1 · Dữ liệu và nguồn

- [x] Xác nhận hash Snapshot dùng cho đối chứng. Gửi manifest và trạng thái hồ sơ 52 báo cáo cho Hiền và Linh. | Đối chứng Dev (bảng trên): **Snapshot v2.0** (`data/reference/snapshot_v2.0_manifest.json`, SHA-256 `1bf32fe1...`; data hashes: `fact_financials_vn30_v2.0.csv` rows=9578 sha256=`9e299c28...`, `fact_financials_wide_v2.0.csv` rows=868 sha256=`99fd77b1...`, source v1.0 sha256=`f883d64e...`). Snapshot v3.0 local manifest: `data/snapshots/v3.0/manifest_v3.0.json` SHA-256 `c0b85a81...`. Hồ sơ 52 báo cáo (TV1/TV4 handoff, nội bộ gitignored): 52/52 `source_report_id` verified, 38 PDF unique có hash, 0 `source_unverified` ở mức report; manifest/index tại `runs/phase4/tv4-v1/handoff/tv1-52-reports/`.
- [x] Bổ sung nguồn còn thiếu hoặc ghi lý do `source_unverified`. Xác nhận các ô ngoại lệ còn mở nếu có. | Không bổ sung nguồn mới vào snapshot khóa. 2 ô CTG FY2022 (`92133805d28a8e03` net_income_parent, `99d7c77684a919cf` net_income_total) = `source_unverified (version/source mismatch)` (snapshot khớp cột so sánh 2022 trong BCTC 2023, không khớp BCTC gốc 2022); Linh (TV5) đã xác nhận H416/H432 chấm theo Snapshot/Gold khóa, không sửa. 3 ô STB đã chốt (2 NCI = convention "-"=0; 1 net_income_parent FY2023 = accepted proxy TM24 p.70). 6 ô `total_liabilities` ngân hàng thiếu trong snapshot khóa (HDB 2022/2023, VPB 2023/2024, MBB 2024/2025) = giới hạn ETL/catalog, cần quyết định TV1+TV2+TV5 ở snapshot phiên bản mới. CSV locator bản gửi Linh: `runs/tv5-audit/chi-batches-20261225-audit-v3-locator-filled.csv` (SHA-256 `443ed34b...`, sửa encoding/note; bản cũ `1a932ac5...` superseded).

## Điều kiện quyết định

**Chưa khóa phiên mù.** Dev-27 gốc của Hiền đạt 17/27 nên bước tiếp theo là một vòng sửa theo bước sai đầu tiên. Bộ B đạt 13/27 nên chưa có bằng chứng đạt yêu cầu về khái quát hóa. Theo kế hoạch vòng 2, hai lượt Dev-27 gốc trên cùng môi trường cần cùng đạt ít nhất 19/27, tối đa 2/27 sai âm thầm và đúng số cao hơn C2.1. Sau đó đối chiếu bộ diễn đạt lại và hồi quy Dev-38. Khi đủ bằng chứng và xác nhận nguồn, cả nhóm ghi quyết định và ký, Hiền và Linh mới lập hồ sơ khóa với hash Gold và scorer.

[Kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev) · [Phiếu TV5 ngày 27/12](tv5-gd4-new-dev-independent-check-20261227.md) · [Quy trình TV4](tv4-gd4-chay-mu.md)
