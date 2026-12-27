# GĐ4 · Bàn giao cổng Dev sau lượt 39f264d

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

## Phân công từ đây

| Người | Việc tiếp theo | Bàn giao |
|---|---|---|
| **Lanh · TV3** | Rà bước sai đầu tiên của 9 lỗi thực thi và D425. Làm một vòng sửa theo nhóm lỗi, rồi chạy lại Dev-27 gốc hai lượt trên cùng môi trường. Phối hợp Hiền chốt gói diễn đạt lại và thực hiện lượt chạy đủ 27 câu theo kế hoạch cổng Dev. | Bảng phân nhóm lỗi, commit sửa, cấu hình chạy và ZIP + SHA-256 từng lượt cho Linh. |
| **Hiền · TV4** | Xác nhận đúng phiên bản 27 câu diễn đạt lại, đối chiếu giữ nguyên ý nghĩa/đáp án và kỳ. Thống nhất máy chạy với Lanh. Phối hợp Linh đối chiếu nhãn của 36 câu giữ riêng khi có phiếu độc lập và nguồn. | Tên và SHA-256 của input, Gold và nhãn kỳ cho Linh qua kênh nội bộ, ZIP + SHA-256 của lượt chạy nếu Hiền vận hành. |
| **Linh · TV5** | Kiểm SHA-256 và chấm độc lập Dev-27 gốc của Hiền và Bộ B `39f264d` bằng Gold và scorer đã duyệt cho từng tập. Xác nhận nhãn bộ diễn đạt lại với Hiền, rồi cập nhật phiếu cổng Dev khi có các lượt mới. | Phiếu đối chiếu với đúng mẫu số từng tập, hash Gold/scorer và kết luận điều kiện khóa. |
| **Cúc · TV2** | Cùng Lanh rà các trace được phân về bộ thực thi. Xác nhận mốc C2.1 và B0 dùng cùng nguồn và quy tắc chấm để đối chiếu số câu đúng. | Kết luận ca thuộc bộ thực thi và kết quả đối chứng cho Linh. |
| **Chi · TV1** | Xác nhận hash Snapshot dùng cho đối chứng và trạng thái hồ sơ nguồn của 52 báo cáo phục vụ phiên mù. Gửi Linh nguồn còn thiếu hoặc lý do `source_unverified`, cùng xác nhận các ô ngoại lệ nếu còn mở. | Manifest Snapshot và trạng thái xác minh nguồn cho Hiền và Linh. |

## Điều kiện quyết định

**Chưa khóa phiên mù.** Dev-27 gốc của Hiền đạt 17/27 nên bước tiếp theo là một vòng sửa theo bước sai đầu tiên. Bộ B đạt 13/27 nên chưa có bằng chứng đạt yêu cầu về khái quát hóa. Theo kế hoạch vòng 2, hai lượt Dev-27 gốc trên cùng môi trường cần cùng đạt ít nhất 19/27, tối đa 2/27 sai âm thầm và đúng số cao hơn C2.1. Sau đó đối chiếu bộ diễn đạt lại và hồi quy Dev-38. Khi đủ bằng chứng và xác nhận nguồn, cả nhóm ghi quyết định và ký, Hiền và Linh mới lập hồ sơ khóa với hash Gold và scorer.

[Kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev) · [Phiếu TV5 ngày 27/12](tv5-gd4-new-dev-independent-check-20261227.md) · [Quy trình TV4](tv4-gd4-chay-mu.md)
