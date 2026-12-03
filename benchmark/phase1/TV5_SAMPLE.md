# Phiếu rà soát mẫu TV5 của Linh — bản trợ lý điền nháp

Ngày lập phiếu 03/12/2026. **Trạng thái: trợ lý đã điền nháp, chờ Linh rà PDF và xác nhận.** Mẫu gồm 5 câu trong bộ 30 câu pilot công khai. Seed ngẫu nhiên là `6dbd2026aafafcc5ccdac1ad86d6cd38`. Để tái lập, tính SHA-256 trên chuỗi UTF-8 `<seed>/<ID>` cho P01–P30, sắp tăng dần theo chuỗi hex, lấy 5 ID đầu theo thứ tự dưới đây.

Trợ lý lấy câu từ `pilot_questions.json`, PDF đúng phiên bản theo `sources/manifest.json`, ghi kết quả nguồn trước rồi so với Gold. Kết quả nguồn và đối chiếu được ghi đầy đủ ngay trong phiếu này. Vì trợ lý từng tham gia sửa Gold, đây **không phải kiểm tra mù độc lập**. Linh cần mở đúng PDF, rà từng trang/ô và phép tính dưới đây, sửa mọi sai khác rồi ghi xác nhận của chính mình. Nếu nhóm yêu cầu kiểm tra mù độc lập, phải dùng người hoặc mẫu khác chưa xem Gold.

Trang ghi dưới đây tính từ trang PDF thứ nhất (không phải số trang in). Cả 5 PDF cục bộ đã khớp SHA-256 trong manifest ngày 03/12/2026.

| ID | Báo cáo để tra | Ô nguồn và đơn vị do trợ lý ghi | Phép tính hoặc hành động trợ lý đề xuất | Trạng thái |
|---|---|---|---|---|
| P19 | TCB quý IV/2024 | Trang PDF 8, báo cáo KQHĐKD hợp nhất, triệu đồng; có “Thu nhập lãi thuần” và “Tổng thu nhập hoạt động”, không có “doanh thu thuần”. | Hỏi lại người dùng muốn chỉ tiêu nào; không tự gán doanh thu thuần cho ngân hàng. Cảnh báo `bank_no_net_revenue` cho TCB/FY2024. | Trợ lý: khớp Gold; Linh: chờ rà. |
| P29 | VCB năm 2024 và TCB quý IV/2024 | VCB PDF tr. 67: LNST 2024 **33.853.117 triệu VND**; tr. 66: VCSH 2023 **165.080.490**, 2024 **196.209.168 triệu VND**. TCB PDF tr. 8: LNST lũy kế 2024 **21.760.104 triệu đồng**; tr. 6: VCSH 2023 **131.616.065**, 2024 **147.939.621 triệu đồng**. | ROE tổng = LNST × 200 / (VCSH đầu + cuối kỳ): VCB **18,7401528111…%**, TCB **15,5676347073…%**. | Trợ lý: khớp Gold 2 dòng; Linh: chờ rà. |
| P12 | MWG quý IV/2024 | Trang PDF 7, mã 10, doanh thu thuần lũy kế năm 2024 **134.341.152.848.802 VND**, năm 2023 **118.279.788.455.442 VND**. | Tăng trưởng năm = `(2024 / 2023 − 1) × 100` = **13,5791284404…%**. | Trợ lý: khớp Gold; Linh: chờ rà. |
| P21 | FPT quý IV/2024 | Trang PDF 8, mã 10, doanh thu thuần quý IV/2024 **17.607.817.805.892 VND**, quý IV/2023 **14.690.412.703.323 VND**. | “Tăng bao nhiêu” mơ hồ giữa chênh lệch **2.917.405.102.569 VND** và tỷ lệ **19,8592453560…%**; hỏi lại. | Trợ lý: khớp Gold; Linh: chờ rà. |
| P10 | HPG quý IV/2024 | Trang PDF 6, mã 10, doanh thu thuần **cả năm** 2024 **138.855.112.131.387 VND**, năm 2023 **118.953.027.893.654 VND**. | Tăng trưởng năm = `(2024 / 2023 − 1) × 100` = **16,7310446738…%**; không dùng cột riêng quý IV. | Trợ lý: khớp Gold; Linh: chờ rà. |

P29 dùng **tổng** lợi nhuận sau thuế và **tổng** vốn chủ sở hữu (gồm lợi ích không kiểm soát), không dùng phần thuộc cổ đông mẹ. Số VCSH VCB năm 2023 là số trình bày lại trên báo cáo năm 2024. Với P19 và P21, kết quả cần khớp là hành động hỏi lại và lý do, không phải một con số tự chọn. Tóm lại, bản trợ lý thấy **5/5 ID khớp Gold**, nhưng phần Linh xác nhận vẫn để trống.

Linh rà từng PDF và phép tính: P19 [ ], P29 [ ], P12 [ ], P21 [ ], P10 [ ]. Sai khác/chỉnh sửa (nếu có): __________

Xác nhận của Linh sau khi rà trực tiếp nguồn (ngày, kết luận 5/5 hoặc nêu ID chưa đạt): __________

Chỉ sau khi Linh xác nhận thực tế mới cập nhật 5 mục trong `review_register.json`; ghi rõ phương pháp là **Linh rà soát bản trợ lý chuẩn bị**, không ghi “Linh tự tính mù” nếu không thực hiện như vậy. Nhóm quyết định có chấp nhận phương pháp này để đóng Phase Gate hay yêu cầu một lượt đối chiếu mù mới.
