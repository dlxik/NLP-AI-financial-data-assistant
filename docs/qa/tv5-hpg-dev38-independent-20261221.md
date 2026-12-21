# TV5: Xác minh độc lập ba ô HPG của Dev 38

Ngày 21/12/2026. Phạm vi xác nhận: ba ô HPG trong đề xuất
`docs/qa/tv4-dev38-hpg-20261220.md`; không phải chữ ký kiểm định toàn bộ
32 ô của addendum 26+4.

## Nguồn và tính toàn vẹn

- BCTC hợp nhất Hòa Phát quý IV/2024, PDF trang 6 (trang in 5),
  [bản gốc trên website Hòa Phát](https://file.hoaphat.com.vn/hoaphat-com-vn/2025/02/bao-cao-tai-chinh-hop-nhat-quy-4-2024.pdf).
- Bản PDF đối chiếu trong gói Chi và trong `benchmark/phase1/sources/` có
  SHA-256 `ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7`.
- ZIP addendum Chi có SHA-256 `9e9d5c2443a5cf094c9e111c26434ecf84c999448e8e79bdcb679d4fdaa6719b`;
  toàn bộ 13 tệp được liệt kê trong `SHA256SUMS.txt` đều khớp.
  ZIP/PDF nội bộ không được đưa vào Git.

## Kết quả đọc độc lập

| Mã | Cột | Giá trị đúng trên PDF (VND) | Tác động Dev 38 |
|---|---|---:|---|
| 60 | Năm 2023 | 6.800.388.315.081 | D2R25 |
| 61 | Năm 2023 | 6.835.064.334.356 | Không câu nào |
| 61 | Năm 2024 | 12.019.599.565.869 | D2R03, D2R04 |

Ô mã 61 năm 2024 có dấu đóng chồng; kiểm tra chéo trên cùng trang:
`12.019.599.565.869 + 421.418.416 = 12.020.020.984.285`
(mã 61 + mã 62 = mã 60). Năm 2023:
`6.835.064.334.356 - 34.676.019.275 = 6.800.388.315.081`.
Ba số Hiền đề xuất đều được xác nhận. Đây là đính chính lỗi chép bảng Dev,
không phải sửa Snapshot v2.0.

## Quyết định đối chứng đề xuất

Đồng ý dùng `pdf-candidate` làm **một bảng nguồn chung cho toàn bộ Dev 38**
khi kiểm hồi quy C2.1/C2.2; dùng Gold đính chính tương ứng chỉ trong phép
đánh giá này. Giữ `legacy` để tái lập điểm cũ. Dev 27 tiếp tục dùng Snapshot
v2.0. Không thay Gold lịch sử, Snapshot, dung sai, mẫu số hay điểm đã công bố;
không diễn giải thay đổi do nguồn dữ liệu là cải thiện mô hình.

Đã chạy `python -m pytest -q tests/test_tv4_dev38.py` (2/2 đạt) và
`python scripts/tv4_dev38.py` trên main mới nhất gộp vào nhánh Linh:

- `pdf-candidate` + Gold đính chính: 38/38 công thức trong dung sai;
- `pdf-candidate` + Gold cũ: 36/38, ngoài dung sai D2R03 và D2R04;
- ba câu có đầu vào thay đổi: D2R03, D2R04, D2R25;
- Snapshot v2.0 + Gold cũ: 24/38; đây là đối chứng khác nguồn,
  không phải tỷ lệ đúng của mô hình C2.1/C2.2.

Chưa chạy lại LLM; những số trên là kiểm tra nguồn, công thức và B0,
không phải điểm C2.1/C2.2. Addendum 26+4 chưa được TV5 xác nhận độc lập
toàn bộ từng ô qua PDF.
