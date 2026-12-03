# Bàn giao nội bộ Snapshot 5 năm — 5 mã pilot (TV1)

- **Ngày tạo:** 03/12/2026
- **Người thực hiện:** Chi — TV1 (Data & ETL)
- **Phiên bản:** `v0.2-pilot-5y` (bản nháp nội bộ, chưa phải Snapshot v1.0)
- **Phạm vi:** `2021Q1..2026Q3` — 23 quý/mã cho `FPT`, `HPG`, `MWG`, `VCB`, `TCB`
- **Schema:** `fact_financials` v0.1-pilot, đơn vị `VND`

---

## 1. Trạng thái bàn giao

Gói dữ liệu đầy đủ đã được dựng **cục bộ** tại:

```text
data/pilot/phase1-handoff/
```

Thư mục này bị `.gitignore` chặn (`data/pilot/*`, `*.parquet`) và **không được
commit lên repository public**. Manifest công khai để đối chiếu hash/độ phủ nằm tại:

[`data/reference/phase1_handoff_manifest_v0.2.json`](../../data/reference/phase1_handoff_manifest_v0.2.json)

Lý do: `kehoach.md` mục 5.1 và `docs/data/tv1_data_licensing_review.md` mục 3.2
quy định không commit/phát hành công khai nguyên bản dữ liệu tải từ API bên thứ ba
hoặc BCTC PDF; chỉ công bố code ETL, schema, manifest link/hash và mẫu minh họa nhỏ.

---

## 2. Nội dung gói

| Tệp | Mô tả |
|---|---|
| `fact_financials_phase1_5y_v0.2.csv` | Snapshot long-format, 973 dòng |
| `fact_financials_phase1_5y_v0.2.parquet` | Cùng dữ liệu, định dạng Parquet |
| `manifest.json` | Hash SHA-256, độ phủ, missing periods, caveats |
| `manifest_pdf.csv` | 115 kỳ báo cáo; 5 PDF đã có, 110 còn thiếu |
| `pdfs/` | 5 PDF nguồn đã tải và kiểm hash |
| `source_cache/` | JSON gốc từ CafeF để tái lập |
| `README.md` | Hướng dẫn dựng lại và kiểm hash |

### Hash dữ liệu

| Tệp | SHA-256 | Bytes |
|---|---|---:|
| `fact_financials_phase1_5y_v0.2.csv` | `3ff515a6acf27bb2567bab02dc8314037977b730a51093e934d4f6f256c10300` | 272.591 |
| `fact_financials_phase1_5y_v0.2.parquet` | `82561dd193d29cd241163bc97d33fb07e9b04afc292170c67da9cd311d5e016f` | 56.068 |

---

## 3. Độ phủ theo mã

| Mã | Quý có | Quý thiếu | Số dòng |
|---|---:|---:|---:|
| `FPT` | 23/23 | — | 207 |
| `HPG` | 23/23 | — | 207 |
| `MWG` | 23/23 | — | 207 |
| `VCB` | 22/23 | `2024Q2` | 176 |
| `TCB` | 22/23 | `2025Q2` | 176 |

- `VCB 2024Q2` và `TCB 2025Q2` không có trong chuỗi quý của CafeF; **không nội suy**.
- Các mã phi tài chính có 9 chỉ tiêu/quý; ngân hàng có 8 chỉ tiêu/quý (thiếu
  `bank_interest_income` vì template CafeF không cung cấp thu nhập lãi gộp).

---

## 4. PDF nguồn

Đã tải và kiểm hash **5/115** báo cáo (kỳ `2024Q4`):

| Mã | `source_report_id` | SHA-256 | Bytes |
|---|---|---|---:|
| `FPT` | `FPT_2024Q4_CONSOL` | `e840b0c6aec6af70d1a225ee9e173e7f038f15746612bf744d5727274c2aab90` | 2.792.119 |
| `HPG` | `HPG_2024Q4_CONSOL` | `ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7` | 7.378.470 |
| `MWG` | `MWG_2024Q4_CONSOL` | `70ec317e9e633c740b8e5daefea5c533b2475910b5c4c1e22d00ed5e196550d4` | 27.977.469 |
| `TCB` | `TCB_2024Q4_CONSOL` | `9d63c3df8567e8db0e90128b069630e7ea5b48a56a8f008a54a4a150942a1765` | 4.429.054 |
| `VCB` | `VCB_2024Q4_CONSOL` | `2f1c19900827b939f4beef52d4ebc83d33651302fc0a220d42ee8b5f9eccdaa4` | 3.275.444 |

- 110 kỳ còn lại đang `MISSING`; danh sách đầy đủ trong `manifest_pdf.csv`.
- **MWG 2024Q4:** bản trong `data/raw/pdfs/MWG/` có hash `d7db02e...` (28.304.184 bytes),
  khác bản gốc từ URL của MWG (`70ec317...`, 27.977.469 bytes). Gói này dùng bản gốc
  từ URL; cần thay bản local bằng bản gốc nếu dùng lại `data/raw/`.

---

## 5. Nguồn và quy ước

- **Dữ liệu cấu trúc:** CafeF `GetReportSummary` (`KQKD` + `CDKT`, `TypeTime=QUY`).
- **`source_ref`:** `cafef:<ticker>:<period>:<template>:<item_code>`.
- **`source_report_id`:** `<ticker>_<year>Q<quarter>_CONSOL`.
- **`as_of_date`:** ước lượng bảo thủ theo hạn nộp báo cáo — Q1/Q3/Q4 +45 ngày,
  Q2 +60 ngày sau ngày kết thúc quý. **Chưa phải ngày công bố thực tế.**
- **`report_version`:** Q1/Q3/Q4 `original`, Q2 `reviewed` (suy luận).
  Q4 dùng **báo cáo quý gốc**, không áp dụng số kiểm toán/restated của báo cáo năm.
- **Chỉ tiêu phái sinh:**
  - `equity_parent = equity_total - nci`
  - `total_operating_income = KQKD_10 + KQKD_9` (ngân hàng)
- **`bank_interest_income`:** không có trong template CafeF; không đưa vào snapshot.

---

## 6. Hạn chế và việc cần làm

1. **Chỉ 5/115 PDF** có sẵn để đối chiếu trực tiếp; 110 kỳ còn lại mới có dữ liệu
   cấu trúc. Cần bổ sung PDF từ cổng IR/HOSE/CafeF trước khi chốt Snapshot v1.0.
2. **`as_of_date` là ước lượng**, chưa dùng ngày công bố thực tế. Cần thay bằng
   ngày công bố của từng báo cáo trước khi dùng cho backtest chính thức.
3. **`report_version` là suy luận**, chưa kiểm tra từng PDF (đặc biệt Q4 và các kỳ
   có điều chỉnh hồi tố). Q4 dùng báo cáo quý gốc, nên **không khớp** với số
   kiểm toán/restated trong báo cáo năm. Ví dụ VCB:
   - `2023Q4` equity: CafeF `168.543.324` triệu VND; báo cáo năm 2024 restated
     `165.080.490` triệu VND.
   - `2024Q4` equity: CafeF `198.956.110` triệu VND; báo cáo năm 2024 kiểm toán
     `196.209.168` triệu VND.
4. **HPG 2024Q4:** CafeF ghi `total_assets = 224.426.091.790.286` VND, trong khi
   `total_liabilities + equity_total = 224.489.704.917.009` VND — lệch
   `63.613.126.723` VND. Dòng `equity_total` khớp PDF pilot; dòng `total_assets`
   cần đối chiếu lại trên PDF gốc.
5. **VCB 2024Q2 / TCB 2025Q2** thiếu trong nguồn; chưa nội suy.
6. **Độ chính xác VND:** CafeF có thể làm tròn đến hàng triệu VND ở một số mã.
   Ví dụ HPG 2024Q4 doanh thu: CafeF `34.490.980.000.000` vs PDF
   `34.490.282.626.689` (lệch `697.373.311` VND). Không dùng bản nháp này để
   chấm Gold sai số 1 VND trước khi đối chiếu PDF.
7. Đây là **bản nháp nội bộ**, chưa thay thế Snapshot v1.0 và chưa được TV4/TV5
   nghiệm thu.

---

## 7. Kiểm hash và tái lập

```powershell
Get-FileHash data/pilot/phase1-handoff/fact_financials_phase1_5y_v0.2.csv -Algorithm SHA256
Get-FileHash data/pilot/phase1-handoff/fact_financials_phase1_5y_v0.2.parquet -Algorithm SHA256

$env:PYTHONPATH='src'
python data/pilot/phase1-handoff/build_phase1_handoff.py
```

Đối chiếu với `manifest.json` mục `data_files` và `pdfs.files`.

---

## 8. Kênh chia sẻ

Gói đầy đủ **không đưa lên Git**. Đề nghị chuyển qua kho nội bộ của nhóm
(Drive/OneDrive/ổ chung) kèm `manifest.json` để đối chiếu SHA-256. Trên Git chỉ
commit manifest công khai và mẫu minh họa nhỏ.
