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

> **Cập nhật 09/12/2026 — TV1 Tuần 3:** kho PDF **115/115** đã hoàn tất và xác minh hash;
> xem [`tv1_pdf_archive_v0.3.md`](tv1_pdf_archive_v0.3.md). Bảng 5 PDF và các mục 4/6
> trên là trạng thái lịch sử của gói v0.2, không phải độ phủ hiện tại. Bản gốc MWG
> `70ec317...` được giữ tại `data/raw/pdfs/MWG/MWG_2024Q4_CONSOL_VERIFIED.pdf`;
> bản local cũ `d7db02e...` không bị ghi đè.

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

## 9. TV4 đối chiếu bản bàn giao f767a82 ngày 03/12/2026

Codex thực hiện theo yêu cầu của Hiền. Đã tính SHA-256 của file ZIP thực nhận (61.056.718 byte), khớp `3867c74270dea2c381ffbc7f4fbdbc0113b94107d9ff9028af8261e63c3cfe18`. Manifest trong ZIP khớp bản công khai. CSV, Parquet và 5 PDF đều khớp kích thước và hash. Bảng CSV có 973 dòng hợp lệ theo schema. Đối chiếu từng dòng theo mã, kỳ, chỉ tiêu với cache CafeF trong ZIP, gồm cả hai phép tính vốn chủ cổ đông mẹ và tổng thu nhập hoạt động, khớp 973/973. Độ phủ thực tế là 113/115 mã–quý, thiếu VCB 2024Q2 và TCB 2025Q2.

| Báo cáo và trang PDF (đếm từ 1) | Kết quả |
|---|---|
| HPG quý IV, tr. 3–5 | Tổng tài sản mã 270 là 224.489.704.917.009 VND, bằng nợ mã 300 cộng VCSH mã 400. Chênh lệch với giá trị CafeF ghi ở mục 6 bằng đúng 63.613.126.723 VND ở dòng **lợi thế thương mại, mã 269**. Chi cần kiểm cách lấy dòng tổng 270 trong cache nguồn trước khi kết luận nguyên nhân. |
| HPG quý IV, tr. 6 | Mã 10 là **34.490.982.426.689 VND**. Mã 01 trừ 02, dòng CSV và khóa KQKD_2 trong cache đều khớp số này đến 1 VND. Ví dụ làm tròn trong mục 6 sai với dữ liệu thực nhận. Đã hiệu chỉnh ô `HPG_q24` và các kết quả dẫn xuất của pilot. |
| FPT quý IV, tr. 7–8 | Mã 10 tr. 8, riêng quý IV, là 17.607.817.805.892 VND. Số cả năm ở cột kế bên. VCSH theo quy ước Gold lấy dòng 400 tr. 7. |
| MWG quý IV, tr. 6–8 | Bản trên máy Hiền đã khớp hash `70ec317…` của v0.2. Tr. 7 có doanh thu riêng quý 34.573.920.777.332 VND; tr. 6 có VCSH đầu năm 23.359.557.967.338 VND. Ghi chú về bản cũ ở mục 4 cần hiểu theo máy được kiểm. |
| VCB năm 2024, tr. 66–67 | PDF mang tên file Q4 nhưng là **báo cáo năm**. VCSH cuối 2024 là 196.209.168 triệu VND, số đầu kỳ trình bày lại là 165.080.490 triệu VND. Hai ô này khớp Gold theo bản năm. Muốn xác minh các số gốc quý trong CafeF cần đúng BCTC quý IV tương ứng. Tr. 67 chỉ có số lũy kế năm. |
| TCB quý IV, tr. 6 và 8 | Trang PDF 6 là trang in 4, có VCSH đầu/cuối kỳ. Trang PDF 8 phân biệt thu nhập lãi và tương tự riêng quý (15.064.961 triệu VND), thu nhập lãi thuần (8.601.817 triệu VND) và tổng thu nhập hoạt động (9.554.599 triệu VND). Có thể dùng ba dòng riêng để kiểm ánh xạ khi nhận CSV. |

Giữ `as_of_date` và `report_version` ở trạng thái ước lượng/suy luận cho các kỳ thiếu bằng chứng công bố. Đặc biệt, bản VCB dùng trong Gold ghi ngày 28/03/2025, sau cả mốc 45 ngày tính từ cuối năm 2024. Hai quý thiếu ảnh hưởng đến mọi cửa sổ TTM cần quý đó. Trường lãi gộp vắng trong manifest ngân hàng phải được xử lý là thiếu đầu vào cho câu hỏi về lãi gộp. Kết quả B0 30/30 sau sửa được đo trên fixture 27 ô của TV4. Nghiệm thu snapshot v0.2 và đối chiếu độc lập của TV5 vẫn mở.

**Đối chiếu CSV với 27 ô bằng chứng PDF của TV4.** Ghép đúng mã, chỉ tiêu và kỳ, dùng số cuối quý cho số dư và cộng đủ bốn quý cho số cả năm. Khớp chính xác 21 ô. Năm ô có chênh lệch (CSV trừ bằng chứng PDF, đơn vị VND): VCSH FPT cuối 2023 (+15.343.738.181), LNST FPT năm 2024 (−4.672.145.849), VCSH TCB cuối 2023 (+12.000.000.000), VCSH VCB cuối 2023 (+3.462.834.000.000) và cuối 2024 (+2.746.942.000.000). Ô còn lại là LNST VCB năm 2024, thiếu quý II để cộng đủ năm. Giữ nguồn và phiên bản riêng cho các số khác nhau trong khi đối chiếu báo cáo từng kỳ.

## 10. Bản tích hợp v0.3 từ ZIP của Chi

Gói nội bộ mới giữ ZIP v0.2 gốc và bổ sung VCB 2024Q2, TCB 2025Q2 từ BCTC hợp nhất. Đối với chỉ tiêu luồng, dùng cột riêng quý. Với số dư, dùng cột cuối kỳ. VCB quý II dùng ngày 30/07/2024 theo thông báo công bố. Ngày ký trên BCTC TCB quý II là 21/07/2025. Bản hồi cứu dùng mốc 22/11/2026 cho các ô bổ sung của TCB vì chưa xác minh ngày công bố thực tế.

Đã kiểm được bản quý IV gốc của VCB. VCSH cuối năm trong báo cáo quý là 198.956.110 triệu VND, còn bản kiểm toán năm dùng trong Gold ghi 196.209.168 triệu VND. Gói lưu cả hai PDF. Bản CSV hồi cứu dùng số theo phiên bản đã ghi cho từng ô và giữ gói nguồn để truy lại giá trị cũ. Các kiểm tra tổng tài sản bằng nợ cộng vốn và vốn tổng bằng vốn cổ đông mẹ cộng lợi ích không kiểm soát đều khớp cho các nhóm đủ thành phần.

Gói v0.3 có 1.008 dòng, 23/23 quý cho mỗi mã, SHA-256 ZIP là `8cc8ed43a4204a4c8cec724faa9a3a333ddf13cd6c44289ce86d22301d5461e1`. Các số liệu quý ngoài phạm vi đối chiếu trực tiếp tiếp tục dùng nguồn CafeF của v0.2. [Manifest v0.3](../../data/reference/phase1_release_v0.3.json) · [Biên bản chạy pilot và lệnh kiểm lại](../reports/integration-review.md)
