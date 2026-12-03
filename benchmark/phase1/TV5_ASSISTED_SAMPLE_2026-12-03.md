# Bản đối chiếu hỗ trợ TV5 — mẫu 5 câu, 03/12/2026

**Người thực hiện:** trợ lý AI. Đây là bản đọc ảnh PDF và tính số hỗ trợ Linh, **không phải Linh tự đọc độc lập**, không thay phiếu `TV5_SAMPLE.md`, không điền `tv5_sampled`/`tv5_result`/`reviewer` trong `review_register.json`, và không tự ký Phase Gate. Trợ lý từng tham gia kiểm tra Gold trước đây nên không được xem là người kiểm tra mù.

Gói zip nội bộ `data/pilot/phase1-tv5-doi-chieu.zip` không có trong workspace này. Dùng đúng 5 ID của `TV5_SAMPLE.md`, nguyên văn câu từ `pilot_questions.json` và 5 PDF theo `sources/manifest.json`. Cả 5 tệp tải về đều khớp SHA-256 manifest. Trang bên dưới là **số trang PDF tính từ 1**, không phải số trang in trên báo cáo. Số và kết quả trong mục này được ghi từ ảnh render PDF trước khi mở Gold để so.

| Câu | Trang, dòng/cột đọc từ PDF | Phép tính hoặc hành động suy ra từ câu hỏi |
|---|---|---|
| P19 — TCB | PDF TCB trang 8, báo cáo KQHĐKD hợp nhất, đơn vị **triệu đồng**. Có `Thu nhập lãi thuần` và `Tổng thu nhập hoạt động`, không có dòng `doanh thu thuần` tương đương doanh nghiệp phi tài chính. | Không tự thay chỉ tiêu. Hỏi người dùng muốn **thu nhập lãi thuần** hay **tổng thu nhập hoạt động**; kèm cảnh báo `bank_no_net_revenue` định vị TCB/FY2024. |
| P29 — VCB | PDF VCB trang 67, dòng `XIII NET PROFIT AFTER TAX`, cột 2024: **33.853.117 triệu VND**. Trang 66, dòng `TOTAL OWNERS’ EQUITY`: 31/12/2023 **165.080.490 triệu VND** (restated), 31/12/2024 **196.209.168 triệu VND**. | `33.853.117 × 200 / (165.080.490 + 196.209.168) = 18,7401528111…%`. Dùng **tổng** LNST và **tổng** VCSH, gồm lợi ích không kiểm soát. |
| P29 — TCB | PDF TCB trang 8, dòng `Lợi nhuận sau thuế`, cột lũy kế 2024: **21.760.104 triệu đồng** (không dùng dòng lợi nhuận của cổ đông ngân hàng). Trang 6, dòng `TỔNG VỐN CHỦ SỞ HỮU`: 31/12/2023 **131.616.065 triệu đồng**, 31/12/2024 **147.939.621 triệu đồng**. | `21.760.104 × 200 / (131.616.065 + 147.939.621) = 15,5676347073…%`. |
| P12 — MWG | PDF MWG trang 7, mã 10 `Doanh thu thuần về bán hàng và cung cấp dịch vụ`, cột lũy kế năm 2024 **134.341.152.848.802 VND**, năm trước **118.279.788.455.442 VND**. | `(134.341.152.848.802 / 118.279.788.455.442 − 1) × 100 = 13,5791284404…%`. |
| P21 — FPT | PDF FPT trang 8, mã 10 `Doanh thu thuần`, cột quý IV/2024 **17.607.817.805.892 VND**, quý IV/2023 **14.690.412.703.323 VND**. | Cụm “tăng bao nhiêu” không rõ chênh lệch tuyệt đối hay tỷ lệ. Hỏi lại; hai cách hiểu cho **2.917.405.102.569 VND** hoặc **19,8592453560…%**. |
| P10 — HPG | PDF HPG trang 6, mã 10 `Doanh thu thuần`, cột cả năm 2024 **138.855.112.131.387 VND**, năm 2023 **118.953.027.893.654 VND**. | `(138.855.112.131.387 / 118.953.027.893.654 − 1) × 100 = 16,7310446738…%`. Không dùng hai cột quý IV cho câu hỏi “cả năm”. |

P29 là một câu có hai dòng nên bảng có sáu dòng kết quả cho năm ID. Các phép chia dùng `Decimal` 32 chữ số; làm tròn theo dung sai Gold chỉ ở bước đối chiếu. Chưa đánh dấu khớp Gold trong bản ghi nguồn ban đầu này.

## So với Gold sau khi ghi kết quả nguồn

| ID | Gold hiện hành | Kết quả bản hỗ trợ | Ghi chú |
|---|---|---|---|
| P19 | `clarify`, cảnh báo ngân hàng TCB/FY2024, hai ứng viên thu nhập lãi thuần/tổng thu nhập hoạt động | Khớp hành động và lý do | Không gán một trong hai chỉ tiêu làm `net_revenue`. |
| P29 | VCB `18,74015281%`, TCB `15,56763471%` | Khớp cả hai dòng | Các giá trị độc lập `18,7401528111…%` và `15,5676347073…%`; dùng tổng LNST/tổng VCSH, không dùng phần thuộc cổ đông mẹ. |
| P12 | MWG `13,57912844%` | Khớp | Tính độc lập `13,5791284404…%`. |
| P21 | `clarify`, hỏi VND hay tỷ lệ phần trăm | Khớp hành động và lý do | Hai cách hiểu có kết quả khác nhau. |
| P10 | HPG `16,73104467%` | Khớp | Tính độc lập `16,7310446738…%` từ cột cả năm. |

**Kết luận của bản hỗ trợ:** 5/5 ID không thấy sai khác với Gold hiện hành trên các PDF/ô đã đọc. Đây **không phải** kết quả đối chiếu độc lập của Linh theo Phase Gate; không thay đổi `TV5_SAMPLE.md` hoặc `review_register.json`. Linh cần tự kiểm lại từ gói nội bộ, ghi kết quả của mình và ký/ghi ngày nếu thực sự đã làm. Nếu muốn ghi nhận bản này như một kiểm tra của trợ lý, phải đặt ở loại bằng chứng riêng, không dùng trường `reviewer=linh`.
