# TV1 — Đối chiếu locator 100 mẫu kiểm toán TV5 (Tuần 4)

- **Người thực hiện:** Chi — TV1 (Data & ETL)
- **Ngày hoàn tất:** 13/12/2026
- **Phạm vi:** Hỗ trợ định vị PDF/trang/dòng cho 100 giá trị đã khóa của TV5; **không** mở lại Snapshot v1.0, không đổi mẫu khóa, không sửa gói 5 ca hay manifest PDF Phase 1.
- **Mẫu khóa:** `runs/tv5-audit/chi-locked-20261206/sample-100.json` — SHA-256 `54ed9eb451fb52a87aa951facfaa7e524b8de93542c5fbfd6fa3fff724fb6220`
- **Tóm tắt công khai:** [`data/reference/tv1_locator_reconciliation_v0.1.json`](../../data/reference/tv1_locator_reconciliation_v0.1.json)
- **Gói chi tiết (Git ignore):** `runs/tv5-audit/locator-reconciliation-20261213/`

## 1. Kết quả

| Hạng mục | Kết quả |
|---|---:|
| Dòng đối chiếu | **100/100** |
| Có locator trang PDF | **100/100** |
| Có locator trang in | **90/100** |
| Có locator dòng | **100/100** |
| Có mã dòng in (số hoặc La Mã) | **85/100** |
| Chỉ có nhãn dòng | **15/100** |
| Pass | **96** |
| Có cờ | **4** |

Trạng thái bằng chứng locator dòng:

| Trạng thái | Số dòng | Ý nghĩa |
|---|---:|---|
| `verified` | 17 | 12 dòng TV1 đã xác minh trực quan + 5 dòng TV1 xử lý thủ công trong gói 5 ca |
| `partial` | 1 | SSB-035: TV1 mới xác minh một phần; mã dòng 400 được giữ như locator một phần, không phải mã template ngân hàng đã xác nhận |
| `reported` | 62 | TV5 ghi mã hoặc nhãn dòng rõ ràng trong biên bản; TV1 chưa xác minh trực quan lại |
| `candidate` | 20 | Mã/nhãn suy ra từ OCR row context, template hoặc nhãn khoản mục; **không** phải locator đã xác minh |

Phân bố nguồn xác minh cấp dòng:

- **12 dòng** TV1 xác minh trực quan trong gói `locked-rebuild-20261206`.
- **1 dòng** TV1 xác minh một phần, sau đó được nâng bằng chứng cứ kết hợp của TV5 (SSB-035).
- **5 dòng** TV1 xử lý thủ công trong gói 5 ca (TV5-024, TV5-049, TV5-054, TV5-095, TV5-100).
- **82 dòng** chỉ dựa trên rà soát PDF độc lập của TV5, không phải lượt xác minh trực quan thứ hai của TV1.

## 2. Bốn cờ và nhãn Policy C

| Ca | Mã | Khoản mục | Giá trị khóa | Giá trị quan sát | Nhãn |
|---|---|---|---:|---:|---|
| TV5-024 | POW | `equity_parent` 2020Q1 | 27.328.893.752.886 | 27.328.893.752.885 | `vendor_1_dong` (lệch 1 VND) |
| TV5-049 | BID | `total_operating_income` FY2024 | 81.096.615.000.000 | 81.060.866.000.000 | `version_mismatch` |
| TV5-054 | GAS | `operating_cash_flow` 2023Q2 | 3.705.638.037.251 | 3.706.530.073.832 | `source_unverified` |
| TV5-095 | GVR | `nci` 2020Q2 | 3.853.400.669.870 | 3.846.485.209.609 | `version_mismatch` |

- Nhãn Policy C được giữ nguyên: **BID-049** và **GVR-095** là `version_mismatch`; **GAS-054** là `source_unverified`.
- **POW-024** là cờ bổ sung `vendor_1_dong`, không phải nhãn Policy C.
- Giá trị quan sát GVR-095 đã sửa từ lỗi gõ `3.846.485.202.609` trong CSV TV5 sang `3.846.485.209.609` theo ảnh crop độ phân giải cao; sai lệch đúng là `6.915.460.261` VND.
- **TV5-100** được gói 5 ca giải quyết thành **pass**: `-1.258.636.758.976 − (-516.488.991.908) = -742.147.767.068`; cả hai PDF đều trước `as_of_date = 2022-10-31`. Vì vậy kết quả đối chiếu là **96 TRUE / 4 FALSE**, thay cho **95 TRUE / 5 FALSE** trong CSV gốc của TV5.

## 3. Bất biến đã kiểm tra

Script đối chiếu dừng nếu bất kỳ điều kiện nào sau đây sai:

- SHA-256 mẫu khóa đúng `54ed9eb4…`.
- 100 dòng của mẫu khóa, ledger gốc và TV5 audit khớp thứ tự `fact_id`; giá trị kỳ vọng khớp mẫu khóa.
- 100/100 PDF trong `data/raw/pdfs_sample_100/` tồn tại và khớp `pdf_sha256`.
- Snapshot long CSV `f883d64e…`, raw CSV `65ebc43b…` và manifest `phase1_pdf_archive_v0.3.csv` (hash LF) `0190723…` không đổi.
- Nhãn Policy C của BID-049, GVR-095, GAS-054 không đổi.
- Không có dòng nào thiếu trang PDF hoặc thiếu cả mã lẫn nhãn dòng.

## 4. Tệp bàn giao

| Tệp | Nội dung | Commit |
|---|---|---|
| `scripts/reconcile_tv5_locator_support.py` | Sinh gói đối chiếu, kiểm hash/bất biến, xuất CSV/JSON/README/SHA256SUMS | Có |
| `data/reference/tv1_locator_reconciliation_v0.1.json` | Tóm tắt công khai: nguồn, hash, counts, Policy C, hạn chế | Có |
| `docs/qa/tv1-100-sample-locator-support.md` | Tài liệu này | Có |
| `runs/tv5-audit/locator-reconciliation-20261213/locator-reconciliation-100.csv` | 100 dòng chi tiết; 22 cột đầu khớp template audit TV5, thêm cột locator/provenance | Không (Git ignore) |
| `runs/tv5-audit/locator-reconciliation-20261213/locator-reconciliation-100.json` | Chi tiết 100 dòng + metadata | Không |
| `runs/tv5-audit/locator-reconciliation-20261213/README.md` | Mô tả gói chi tiết | Không |
| `runs/tv5-audit/locator-reconciliation-20261213/SHA256SUMS.txt` | Hash của CSV/JSON/README | Không |

Hash gói chi tiết tại lần chạy 13/12/2026:

- CSV: `1e094c05f24ca06649ab8e3679502d3dd2787ec180dbb0cf83eb47422a9b3831`
- JSON: `bed087862db0deeb519a2ed6d71d35e089a29174a8b628322040099b50f9683c`
- README: `7bb4f1a80b2e3fc3d60ebf2f45a1cd468859b7372f41849f5914459d33f184a0`

## 5. Tái lập

```powershell
# Kiểm tra bất biến, không ghi tệp
python scripts/reconcile_tv5_locator_support.py --check

# Ghi lại gói chi tiết và tóm tắt công khai
python scripts/reconcile_tv5_locator_support.py --write
```

## 6. Hạn chế

- Đây là **đối chiếu locator bổ sung**, không phải lượt xác minh trực quan thứ hai của TV1 trên 100 PDF. Gói gốc vẫn giữ thống kê **12 verified / 1 partial / 87 pending**.
- 62 dòng `reported` dựa trên mã/nhãn do TV5 ghi; 20 dòng `candidate` dựa trên OCR/template/nhãn khoản mục. Các dòng `candidate` có trang PDF làm neo nhưng chưa được người xác minh mã dòng in.
- Một số PDF không in số trang; `printed_page` chỉ có ở 90/100 dòng. `pdf_page` có đủ 100/100.
- Không thay đổi mẫu khóa, Snapshot v1.0, gói 5 ca, GAS Q1 trace hoặc `phase1_pdf_archive_v0.3.csv`.
- Không sửa CSV gốc của TV5. Các khác biệt 95/5 → 96/4 và giá trị GVR-095 được ghi trong gói đối chiếu này, không ghi đè dữ liệu TV5 đã bàn giao.

## 7. Liên hệ với cổng GĐ2

Tài liệu `docs/qa/phase2-tv5-progress.md` vẫn phản ánh trạng thái trước đối chiếu (88 trang/dòng chưa định vị). Gói này bổ sung locator cho **100/100 trang** và **100/100 dòng**, nhưng chỉ **17 dòng verified + 1 partial** về locator; phần còn lại là TV5-reported hoặc candidate. Vì vậy gói này hỗ trợ TV5 rà soát, không tự động đóng cổng GĐ2 và không thay thế phán quyết của TV5.
