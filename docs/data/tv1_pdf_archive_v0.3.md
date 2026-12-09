# Kho PDF báo cáo gốc pilot 5 mã — v0.3 (TV1 — Tuần 3)

- **Người thực hiện:** Chi — TV1 (Data & ETL)
- **Ngày hoàn tất:** 09/12/2026
- **Phạm vi:** 5 mã `FPT`, `HPG`, `MWG`, `VCB`, `TCB`; `2021Q1..2026Q3`; 23 kỳ/mã; **115 báo cáo**
- **Manifest đích:** [`phase1_pdf_archive_v0.3.csv`](../../data/reference/phase1_pdf_archive_v0.3.csv) — giữ nguyên, không sửa
- **Biên bản xác minh:** [`pilot_pdf_verification_v0.3.json`](../../data/reference/pilot_pdf_verification_v0.3.json)

## 1. Kết quả

- **115/115** báo cáo có PDF trong `data/raw/pdfs/<MÃ>/`.
- **115/115** SHA-256 khớp `expected_sha256` của manifest v0.3; không có tệp sai hash nào được đưa vào kho.
- Tổng dung lượng: **936.226.491 bytes (~892,86 MiB)**.
- `node benchmark/phase1/validate.mjs --require-pdfs` báo **5/5 local PDF hashes** sau khi đặt bản MWG gốc URL vào `benchmark/phase1/sources/MWG_BCTC_Q4_2024.pdf`.
- Phân bố: 23 báo cáo/mã.

| Mã | Báo cáo | Dung lượng (MiB) |
|---|---:|---:|
| `FPT` | 23 | 122,22 |
| `HPG` | 23 | 152,02 |
| `MWG` | 23 | 258,70 |
| `TCB` | 23 | 108,89 |
| `VCB` | 23 | 251,03 |
| **Tổng** | **115** | **892,86** |

Nguồn tệp:

- **96 PDF** tải mới từ `pdf_url` trong manifest.
- **16 PDF** tái sử dụng từ kho 100 mẫu / gói pilot đã có, sau khi hash khớp.
- **3 PDF** đã nằm sẵn đúng hash trong `data/raw/pdfs/` (FPT, HPG, TCB kỳ `2024Q4`).

Không có tệp nào bị ghi đè. Các bản cũ khác hash được giữ nguyên bên cạnh bản đã xác minh.

## 2. Cách xác minh

1. Đọc manifest v0.3 (115 dòng, mỗi dòng có `pdf_url` và `expected_sha256`).
2. Nếu PDF đã có trong kho hoặc trong gói 100 mẫu và hash khớp, tái sử dụng.
3. Nếu chưa có, tải về tệp tạm, tính SHA-256; chỉ chuyển vào `data/raw/pdfs/` khi khớp.
4. Tệp sai hash hoặc lỗi tải được giữ riêng trong `runs/chi-week3-20261209/mismatches/` hoặc ghi lỗi, không ghi đè PDF đang có.
5. Sinh `SHA256SUMS.txt`, JSON xác minh và chạy lại bằng script độc lập.

Hash văn bản (CSV/JSON) dùng quy ước **SHA-256 trên bytes UTF-8 với newline LF**, khớp `text_hash_method` trong `phase1_release_v0.3.json`. Hash PDF tính trên nguyên bytes nhị phân.

## 3. Hai ca lệch phiên bản

### MWG 2024Q4

- Manifest v0.3 trỏ tới `data/raw/pdfs/MWG/MWG_2024Q4_CONSOL.pdf` với hash kỳ vọng `70ec317e…`.
- Tệp local hiện có tại đường dẫn đó là bản khác: `d7db02e6…`, 28.304.184 bytes. **Không xóa, không ghi đè.**
- Bản gốc từ URL đã được lưu tại `data/raw/pdfs/MWG/MWG_2024Q4_CONSOL_VERIFIED.pdf`, 27.977.469 bytes, hash `70ec317e…`.
- `pilot_pdf_verification_v0.3.json` trỏ tới bản `_VERIFIED`. Manifest CSV vẫn giữ nguyên để không phá hash `0190723…` đã ghim trong `phase1_release_v0.3.json`.

### VCB 2024Q4

Tồn tại hai phiên bản, phục vụ hai mục đích khác nhau:

| Tệp | Hash | Bytes | Vai trò |
|---|---|---:|---|
| `VCB_2024Q4_ORIGINAL.pdf` | `842e77ae…` | 12.767.451 | Bản quý IV gốc từ URL, dùng trong kho 115 báo cáo |
| `VCB_2024Q4_CONSOL.pdf` | `2f1c1990…` | 3.275.444 | Bản năm/kiểm toán đã dùng cho pilot và Gold |

Cả hai được giữ. Biên bản v0.3 trỏ tới bản `_ORIGINAL`; bản `_CONSOL` không bị thay thế.

## 4. Tệp bàn giao

| Tệp | Nội dung | Commit |
|---|---|---|
| `data/reference/pilot_pdf_verification_v0.3.json` | 115 dòng: đường dẫn, hash kỳ vọng/thực tế, bytes, nguồn, trạng thái | Có |
| `scripts/verify_pdf_archive.py` | Kiểm tra độc lập 115 tệp + đối chiếu manifest | Có |
| `scripts/fetch_pdf_archive.py` | Tải/tái sử dụng PDF còn thiếu, chỉ nhận tệp khớp hash | Có |
| `runs/chi-week3-20261209/pilot-pdf-archive-verification.csv` | 115 dòng chi tiết của lần chạy | Không (Git ignore) |
| `runs/chi-week3-20261209/SHA256SUMS.txt` | 115 dòng hash + đường dẫn tương đối | Không |
| `runs/chi-week3-20261209/pilot-pdf-archive-summary.json` | Tổng hợp counts/bytes/manifest hash | Không |
| `runs/chi-week3-20261209/independent-recheck.json` | Kết quả kiểm tra lại độc lập, 0 lỗi | Không |

## 5. Tái lập

Kiểm tra lại toàn bộ kho (không cần mạng):

```powershell
python scripts/verify_pdf_archive.py --report runs/pdf-archive-recheck.json
```

Tải bổ sung các tệp còn thiếu rồi xác minh:

```powershell
python scripts/fetch_pdf_archive.py
python scripts/verify_pdf_archive.py
```

PDF nằm ngoài Git (`data/raw/*` bị ignore). Chỉ commit manifest, JSON xác minh, script và tài liệu.

Kiểm tra benchmark TV4 (cần bản MWG gốc URL trong thư mục nguồn):

```powershell
Copy-Item data/raw/pdfs/MWG/MWG_2024Q4_CONSOL_VERIFIED.pdf benchmark/phase1/sources/MWG_BCTC_Q4_2024.pdf
node benchmark/phase1/validate.mjs --require-pdfs
```

## 6. Giới hạn

- Hash khớp xác nhận **đúng tệp nguồn**, không thay thế việc TV5 kiểm tra độc lập 100 mẫu/Gold.
- Phase Gate 1 vẫn cần TV5 rà PDF và chạy phiên tấn công bộ chấm; việc này chỉ đóng phần "kho PDF gốc" của TV1.
- Các PDF 2026Q2/Q3 có thể được nhà phát hành cập nhật về sau; biên bản giữ hash tại ngày 09/12/2026.
- Manifest v0.3 và Snapshot v1.0 là artifacts đã đóng băng; tài liệu này không sửa hai artifacts đó.
