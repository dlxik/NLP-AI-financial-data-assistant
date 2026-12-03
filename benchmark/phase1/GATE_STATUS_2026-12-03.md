# Trạng thái cổng GĐ1 — kiểm tra ngày 03/12/2026

**Kết luận: chưa nghiệm thu GĐ1.** Đây là biên bản kiểm tra kỹ thuật do trợ lý thực hiện, không phải phiếu đối chiếu độc lập của Linh hoặc biên bản chấp thuận của nhóm. Không đổi `human_gate` trong manifest và không điền thay người kiểm vào `review_register.json`.

## Bằng chứng đã kiểm lại trong checkout này

| Hạng mục | Kết quả |
|---|---|
| `node benchmark/phase1/validate.mjs --require-pdfs` | Đạt: 30 câu, 27 ô, 35 dòng kết quả/so sánh, 6 cặp đối lập, hash 5/5 PDF nguồn. |
| `python -m pytest -q tests/evaluation/test_attack_cases.py tests/evaluation/test_phase1_gold_integration.py` | Đạt: 16 test. |
| `node --test benchmark/phase1/*.test.mjs` | Đạt: 6 test. |
| `python -m pytest -q` | Đạt: toàn bộ 470 test. |
| `node benchmark/phase1/validate.mjs --gate` | Chưa đạt: 0 mục Hiền còn chờ, 0/5 bản ghi TV5 trong mẫu đạt; mã thoát 2. |

`TV5_ASSISTED_SAMPLE_2026-12-03.md` đã ghi phép tính/hành động và vị trí nguồn cho P19, P29, P12, P21, P10; bản hỗ trợ thấy 5/5 khớp Gold. Trợ lý đã biết và từng tham gia sửa Gold, nên kết quả này **không phải kiểm tra mù** và không thay được chữ ký của Linh.

Snapshot v0.3 và ZIP đối chiếu nội bộ được nêu trong `docs/reports/integration-review.md`/manifest nhưng không có trong checkout này (`data/pilot/phase1-v0.3/fact_financials.csv` và `data/pilot/phase1-tv5-doi-chieu.zip` đều vắng). Vì vậy kết quả B0 30/30 trên Snapshot 5 năm chỉ là kết quả đã ghi trong hồ sơ bàn giao, **chưa được tái chạy tại lần kiểm này**. Không được đồng nhất validator 27 ô/5 PDF với kiểm tra toàn bộ 115 PDF của Snapshot v0.3.

## Các việc bắt buộc để đóng cổng

1. **Linh (TV5)** tự đọc nguyên văn 5 câu đã rút, kiểm đúng phiên bản PDF trong `sources/manifest.json`, ghi trang/ô/đơn vị, phép tính hoặc lý do hỏi lại vào `TV5_SAMPLE.md` trước khi mở Gold. Sau đó so Gold, ghi sai khác nếu có, điền đúng 5 bản ghi P19/P29/P12/P21/P10 trong `review_register.json` với `tv5_sampled`, kết quả, người kiểm và ngày thực tế. Không sao chép bản hỗ trợ như kết quả tự đọc.
2. **Hiền và Linh** xử lý mọi sai khác trước khi duyệt. Nếu sửa nguồn, câu, Gold hoặc quy tắc, cập nhật hash/manifest và kiểm lại các bản ghi bị ảnh hưởng. Chạy lại `node benchmark/phase1/validate.mjs --gate --require-pdfs`; yêu cầu 5/5 bản ghi TV5 `pass` và mã thoát 0.
3. **Cả nhóm** kiểm biên bản Phase Gate trong `HANDOFF.md`: xác nhận bộ chấm/ca tấn công, 6 cặp đối lập trên Snapshot đã thống nhất, quyết định giữ VCB/TCB trong mẫu chính, và chốt phiên bản chỉ số/quy tắc/Gold/bộ chấm để chuyển GĐ2. Ghi người tham gia, ngày và phiên bản được duyệt. Chỉ sau đó mới cập nhật `human_gate` và công bố GĐ1 hoàn tất.

Nếu cần tái lập kết quả B0/115 PDF v0.3 trước khi họp, lấy đúng các ZIP nội bộ và kiểm hash theo `data/reference/phase1_release_v0.3.json`, rồi chạy các lệnh trong `docs/reports/integration-review.md`. Không tải hoặc công khai lại kho PDF nội bộ nếu chưa kiểm quyền chia sẻ.
