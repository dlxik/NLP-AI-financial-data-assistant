# Biên bản đối chiếu cổng Giai đoạn 2 và bàn giao Giai đoạn 3

Ngày lập: 07/12/2026. Phạm vi: ghi nhận bằng chứng nghiệm thu Giai đoạn 2 và các điều kiện để chạy Test mù ở Giai đoạn 3. Linh xác nhận nhóm chọn **phương án C: giữ Snapshot hiện tại và ghi rõ ngoại lệ**, không phát hành Snapshot A/B mới ở thời điểm này. Biên bản ghi lời xác nhận đó, không gán chữ ký cho thành viên khác.

## Kết quả đã đối chiếu

| Hạng mục | Bằng chứng hiện có | Kết luận TV5 |
| --- | --- | --- |
| Snapshot v1.0 | `fact_financials_vn30_v1.0.csv`: 9.582 dòng, SHA-256 `f883d64e41e8ae789c956a0a14464994830f56492feb8a3c756b6a68b4b19352`; mẫu kiểm 100 dòng SHA-256 `54ed9eb451fb52a87aa951facfaa7e524b8de93542c5fbfd6fa3fff724fb6220` | Hash và số dòng kiểm lại trên máy TV5. Nhóm chọn giữ nguyên bản này theo C cho thí nghiệm, kèm các ngoại lệ bên dưới; không đổi mẫu khóa. |
| Kiểm 100 mẫu | TV5 đọc 100/100 mẫu; 95 khớp cặp PDF ban đầu, 5 sai lệch đã lập phiếu. Chi đã giải trình POW-024, GVR-100, BID-049, GVR-095 và gửi addendum GAS-054. | POW lệch 1 VND ở dữ liệu VCI; GVR-100 khớp khi dùng 6M reviewed có trước ngày hỏi. BID-049/GVR-095 dùng giá trị bản công bố sau ngày `as_of_date`; GAS-054 chỉ truy được tới VCI Q2 có `cfa104=-892.036.581`, chưa có PDF nhà phát hành xác nhận Q2 standalone. |
| Phiếu nhãn độc lập | 25 nhãn ban đầu, 24/25 trùng, Cohen's κ = 0,8843; ca bất đồng đã giữ nhãn ban đầu và chốt nhãn hành động `clarify` theo R9. | Phần TV5 đã hoàn thành; không đưa câu Test nội bộ vào Git. |
| Rà họ Test | Hiền và Linh rà 42/42 câu, giữ 5 cặp kiểm tra nhất quán và không đếm trùng năng lực. | Danh sách câu đã rà. Đây chưa phải bằng chứng Gold chính thức đã niêm phong. |
| Sandbox | TV5 chạy 12/12 ca hồi quy Sandbox trên Python 3.11.9, Pandas 3.0.3, pytest 9.1.1; các bộ test liên quan đều xanh. | Nghiệm thu trong phạm vi ca đã thử, không phải chứng nhận an toàn tổng quát. |

## Quyết định nhóm được Linh xác nhận

1. **Chính sách Snapshot/PIT:** Nhóm chọn C cho thí nghiệm GĐ3: giữ nguyên Snapshot hash trên, gắn `version_mismatch` cho BID-049/GVR-095 và `source_unverified` cho GAS-054. Hai giá trị công bố muộn không được gọi là point-in-time hợp lệ tại `as_of_date` gốc. Policy C không đủ cho khẳng định production/backtest PIT; nếu sau này chọn A/B phải tạo Snapshot/hash và lượt chạy mới, không sửa lén bản đang khóa.
2. **GAS-054 và POW-024:** Nhóm giữ số hiện tại như ngoại lệ có ghi giới hạn. GAS là số VCI Q2 chưa được PDF nhà phát hành xác nhận; POW lệch 1 VND với PDF. Không thay số hoặc gắn nhãn “đã khớp PDF” cho hai ca này.
3. **Test/Gold:** Hiền đối chiếu Gold với đúng Snapshot cuối và ghi hash Test + Gold đã niêm phong vào hồ sơ giữ riêng. `benchmark/phase2/decisions.json` hiện gọi Gold là sơ bộ; không dùng hash Gold sơ bộ làm bằng chứng niêm phong.

## Trạng thái bàn giao

Biên bản chung do Linh (TV5) tổng hợp: Chi (TV1) phụ trách nguồn và hash Snapshot; Hiền (TV4) phụ trách niêm phong Test/Gold; Linh phụ trách kết luận kiểm toán 100 mẫu và QA Sandbox. Các vai trò này không thay thế xác nhận hoặc chữ ký riêng của từng người.

**Cổng dữ liệu GĐ2 được nhóm chấp nhận theo C với các giới hạn trên.** Có thể chuẩn bị và tối ưu trên Dev ở GĐ3. **Chưa chạy hoặc công bố kết quả Test mù chính thức** dựa trên biên bản này cho tới khi Hiền xác nhận hash Gold/Test đã niêm phong và nhóm chốt cấu hình chạy chung; repo hiện mới ghi hash Gold sơ bộ. Sau đó TV5 chấm các log Test do Hiền bàn giao, tính bốn đại lượng, độ đúng theo cặp, bootstrap theo họ và phương sai giữa các lượt chạy.

Tham chiếu: `kehoach.md` mục 3.2 và 4.1; `docs/qa/phase2-tv5-progress.md`; phiếu cùng chứng cứ PDF/VCI nằm trong `runs/tv5-audit/` (nội bộ, không commit).
