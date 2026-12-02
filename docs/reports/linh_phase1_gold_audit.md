# TV5 — kiểm tra độc lập Gold export giai đoạn 1

> Cập nhật 03/12/2026: TV4 đã xác nhận lại bằng ảnh PDF và sửa `HPG_fy24`
> thành `138855112131387` trong nguồn/Gold; xem
> `benchmark/phase1/SOURCE_CORRECTION_2026-11-29.md`. CSV bằng chứng TV1 đã được
> tái tạo cùng giá trị trong lần tích hợp này. Phần dưới là biên bản phát hiện
> gốc, không còn là sai lệch số hiện hành; xác nhận người thật/TV5 vẫn chờ.

Ngày 29/11/2026. Đây là kiểm tra do trợ lý thực hiện hỗ trợ phần việc TV5, **không phải chữ ký xác nhận của Linh hoặc Hiền**, không phải điểm chính xác của B0/LLM và không thay thế rà soát thủ công toàn bộ PDF.

## Bộ chấm và adapter

- Nạp được 30 `GoldCase` từ `benchmark/phase1/evaluation/gold.json`: 23 `ok`, 5 `needs_clarification`, 1 `empty_valid`, 1 `missing_data`; không trùng ID.
- Test adapter Node: 6/6 đạt. Validator TV4: 30 câu, 27 ô nguồn, 35 dòng kết quả/so sánh và 6 cặp đối chứng nhất quán nội bộ. Chỉ có 1/5 PDF nguồn tải tại máy kiểm tra này; chưa chạy `--require-pdfs` thành công tại đây.
- Test bộ chấm Python trên Gold thật bắt được hoán đổi giá trị, mã, kỳ; cảnh báo thiếu mã/kỳ; và chiến thuật luôn hỏi lại. Không dùng Gold làm prediction để công bố độ chính xác hệ thống.
- Đã sửa bộ chấm: với Gold chỉ định `ticker` và `period`, warning bắt buộc phải nêu **đủ và đúng cả hai**. Trước đó warning chỉ nêu một trong hai vẫn có thể qua.
- Toàn bộ pytest hiện chạy đạt. Chưa có prediction pilot thật từ B0/LLM, nên chưa có `A/N`, `W/A`, `(A-W)/N` thực nghiệm.

## Mẫu PDF độc lập — HPG

Nguồn: `benchmark/phase1/sources/HPG_2024Q4.pdf`, SHA-256 `ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7`, khớp manifest. Đã render và xem trực tiếp trang PDF số 6, dòng mã 10 (doanh thu thuần).

| Ô | Đọc từ ảnh PDF | Trong `source_cells.json` | Kết luận |
|---|---:|---:|---|
| `HPG_q24` | 34.490.982.426.689 | 34.490.982.426.689 | Khớp |
| `HPG_q23` | 34.383.804.927.755 | 34.383.804.927.755 | Khớp |
| `HPG_fy24` | **Có vẻ 138.855.112.131.387** | **138.855.112.131.887** | Cần Hiền xác nhận lại từ PDF gốc |

Tính độc lập P04 từ hai ô quý: `(34.490.982.426.689 / 34.383.804.927.755 - 1) × 100 = 0,309673985...%`, khớp Gold `0,30967399%` trong dung sai. Lần thử nháp trước đó gõ nhầm một chữ số ở tử số; đã tính lại và không ghi nhận lỗi P04.

Nếu ô `HPG_fy24` trên PDF đúng là `...387`, bản chép đang lệch 500 VND, vượt dung sai 1 VND của Gold. Các kết quả/phần diễn giải phụ thuộc trực tiếp cần tái tạo sau khi chốt ô nguồn: **P07, P10, P20, P30**. Validator hiện tính từ `source_cells.json` nên chỉ chứng minh nhất quán nội bộ, không phát hiện sai khác với ảnh PDF.

## Việc còn chờ

1. **Hiền:** xác nhận `HPG_fy24` bằng mắt trên trang PDF số 6, tốt nhất có người thứ hai kiểm tra. Nếu đúng `...387`, sửa số gốc trong `build.mjs` và `audit.mjs`, tái tạo các artifact TV4/export, rồi chạy validator và test; không sửa trực tiếp một tệp Gold đơn lẻ.
2. **Linh:** xác nhận độc lập các PDF/ô nguồn còn lại theo mẫu có ghi người kiểm tra; chỉ sau đó mới cập nhật trạng thái TV5 trong `review_register.json`. Báo cáo này chưa đánh dấu `tv5_sampled` vì không thể thay chữ ký người thật.
3. **TV3 + TV5:** thống nhất định dạng kỳ FY/9M/TTM, ROE tổng so với ROE thuộc cổ đông mẹ, dạng trả lời P25/P26, và `item_code` bắt buộc cho P28. Bộ chấm hiện kiểm tra mã + kỳ warning, **chưa chứng minh warning gọi đúng đầu vào `total_equity`**.
4. **TV3:** xuất predictions pilot thật theo Output Contract để TV5 chấm chỉ số hệ thống; không báo accuracy từ các test giả lập.

Kết luận: phần tích hợp và kiểm thử bộ chấm TV5 đã làm được trên Gold mới; Phase Gate 1 **chưa đạt** vì bằng chứng PDF/human review và prediction pilot vẫn chưa đủ.
