# Bàn giao dữ liệu pilot & thống nhất schema đầu vào (TV1 ↔ TV2 ↔ TV4)

| | |
|---|---|
| **Ngày chốt lại** | 30/11/2026 |
| **Người bàn giao** | Chi — TV1 (Data & ETL) |
| **Phối hợp** | Cúc — TV2 (Semantic Layer & B0/C), ủy quyền toàn quyền chốt schema |
| **Bộ mã pilot** | **`FPT`, `HPG`, `MWG`, `VCB`, `TCB`** (3 phi tài chính + 2 ngân hàng) |
| **Phạm vi** | Giai đoạn 1 → nền Giai đoạn 2; không thay quy tắc chấm hay quy trình nghiệm thu của TV4/TV5 |

---

## 1. Các quyết định đã chốt

1. **Bộ 5 mã:** giữ nguyên lựa chọn ban đầu của TV1 là `FPT, HPG, MWG, VCB, TCB`.
   `VNM` và `CTG` vẫn là mã `KEEP` nhưng không còn cờ `is_pilot`.
2. **TV4 đã đổi theo bộ mã này:** 30 câu, 27 ô nguồn, Gold, file `evaluation/gold.json`
   và manifest PDF được sinh lại từ `benchmark/phase1/build.mjs` + `audit.mjs`.
   `node benchmark/phase1/validate.mjs` đạt; `audit.mjs` đối chiếu 27 ô và 26 kết quả số.
   Cấu trúc 30 câu, 6 cặp đối lập và quy ước ROE **không đổi**.
3. **ROE pilot:** dùng `roe_total` = tổng LNST / bình quân tổng VCSH (gồm lợi ích CĐ không
   kiểm soát), như Gold TV4. `roe_ttm` chính thức của TV2 (LNST/VCSH cổ đông mẹ) giữ nguyên.
   `roe_total` được khai báo `official=False` để không lẫn vào 14 chỉ số GĐ2.
4. **Schema đầu vào:** TV1 giữ `fact_financials` (long format, `report_version` chữ,
   `consolidation_scope`); TV2 nhận qua `fin_assistant.etl.semantic_adapter`. Không sửa
   `FactStore`, không đưa thẳng `fact_financials` vào TV2 khi chưa qua adapter.

> Lưu ý trung thực: việc đổi bộ mã làm vô hiệu duyệt Gold ngày 28/11.
> `HIEN_APPROVAL.md` và `review_register.json` đã cập nhật hash bản mới, nhưng
> `hien_checked_source`, `hien_recalculated` và mẫu TV5 vẫn chưa hoàn tất —
> `validate.mjs --gate` vì thế vẫn báo `GATE NOT APPROVED`. Đây là trạng thái đúng.

---

## 2. Hiện vật bàn giao

| Hiện vật | Đường dẫn | Ghi chú |
|---|---|---|
| VN30 đóng băng + cờ pilot | `data/reference/vn30_constituents_2026-11-27.csv` | 30 mã; 5 mã `is_pilot=true` |
| Manifest 115 báo cáo | `data/reference/pilot_pdf_manifest_2021_2026.csv` | 5 dòng có URL + SHA-256, trạng thái `VERIFIED`; 110 `PENDING` |
| Biên bản hash PDF | `data/reference/pilot_pdf_verification.json` | 5/5 khớp, ngày 30/11/2026 |
| PDF nguồn (5 file) | `data/raw/pdfs/<TICKER>/<source_report_id>.pdf` | **Không commit** (bản quyền/dung lượng) |
| 30 câu / Gold / 27 ô / fixture | `benchmark/phase1/*.json` | Đã sinh lại theo bộ mã mới |
| Bản xuất Gold cho TV5 | `benchmark/phase1/evaluation/gold.json` | `node benchmark/phase1/export-evaluation.mjs` |
| Snapshot 27 dòng để thử adapter | `data/reference/tv4_evidence_fact_financials_v0.1.csv` | Tạo lại từ `source_cells.json`, có `source_ref` tới trang/dòng PDF |
| Script dựng snapshot | `src/fin_assistant/etl/pilot_snapshot.py` | Byte-for-byte lặp lại được |
| Adapter TV1 → TV2 | `src/fin_assistant/etl/semantic_adapter.py` | `build_fact_store(...)` |
| Script kiểm PDF | `scripts/verify_pilot_pdfs.py` | `--download --write-manifest --strict` |
| Test tích hợp | `tests/etl/test_pilot_handoff.py`, `tests/etl/test_semantic_integration.py` | 12 test, khớp Gold thật |

---

## 3. Ánh xạ schema TV1 → `FactStore`

| `fact_financials` (TV1) | `FactStore` (TV2) | Quy tắc |
|---|---|---|
| `ticker` | `ticker` | Uppercase, bỏ khoảng trắng |
| `entity_group` | `companies.group` | Lọc `keep_status == KEEP` |
| `consolidation_scope` = `consolidated`/`parent` | `scope` = `consolidated`/`separate` | `parent → separate` |
| `report_version` chữ | `report_version` int | `original/reviewed/audited/restated → 1/2/3/4` |
| `period_type = FY` | `YTD` (flow) hoặc `Q` (stock), quý 4 | `FactStore` chỉ nhận `Q`/`YTD` |
| `item_code` | `item_code` | Bảng dưới |
| `is_restated`, `derived_from` | cùng tên | `NaN → ""`/`False` |

| TV1 | TV2 | TV1 | TV2 |
|---|---|---|---|
| `net_revenue` | `IS.NET_REVENUE` | `gross_profit` | `IS.GROSS_PROFIT` |
| `net_income_total` | `IS.NPAT` | `net_income_parent` | `IS.NPAT_PARENT` |
| `total_assets` | `BS.TOTAL_ASSETS` | `total_liabilities` | `BS.TOTAL_LIABILITIES` |
| `equity_total` | `BS.EQUITY_TOTAL` | `nci` | `BS.NCI` |
| `equity_parent` | `BS.EQUITY_PARENT` | `bank_interest_income` | `IS.BANK_INTEREST_INCOME` |
| `net_interest_income` | `IS.BANK_NII` | `total_operating_income` | `IS.BANK_TOI` |

Ngân hàng (`VCB`, `TCB`) **không có** `net_revenue` ở cả hai schema.
`get_metric(..., "net_revenue", "VCB"/"TCB")` trả `needs_clarification` +
`bank_no_net_revenue` và **không đọc ô số nào**.

---

## 4. Quy ước số liệu trong snapshot 27 ô

- 27 dòng, 5 mã, kỳ `2023Q4 / FY2023 / 2024Q4 / FY2024` + 2 điểm VCSH đầu/cuối năm.
- Đơn vị: `million_VND` (VCB, TCB) nhân 1.000.000; `unit = "VND"` cho mọi dòng.
- `as_of_date` = `2026-11-22` (ngày TV4 lấy bằng chứng / `question_date`) — mốc bảo thủ,
  không rò rỉ số liệu công bố sau ngày hỏi.
- `report_version`: `original` cho BCTC quý chưa kiểm toán, `audited` cho BCTC năm;
  chỉ ô `(restated)` mới mang `is_restated = True`.
- Nguồn số mới:
  - **MWG:** dùng cùng một BCTC hợp nhất quý IV/2024 cho cả 7 ô. Trang PDF 7 có doanh thu quý và cả năm, trang 8 có LNST và trang 6 có VCSH. Số dư đầu năm là `23.359.557.967.338` VND.
  - **TCB:** LNST cả năm `21.760.104` và VCSH `131.616.065` / `147.939.621` (triệu VND),
    đọc từ BCTC hợp nhất quý IV dạng scan bằng OCR, đã đối chiếu trang 6 và 8.
- `source_ref` = `<file PDF>#page=<trang>;row=<dòng>;column=<cột>`.

---

## 5. PDF nguồn đã bàn giao

| Mã | `source_report_id` | File local (ignored) | SHA-256 (đã khớp) |
|---|---|---|---|
| FPT | `FPT_2024Q4_CONSOL` | `data/raw/pdfs/FPT/FPT_2024Q4_CONSOL.pdf` | `e840b0c6aec6af70d1a225ee9e173e7f038f15746612bf744d5727274c2aab90` |
| HPG | `HPG_2024Q4_CONSOL` | `data/raw/pdfs/HPG/HPG_2024Q4_CONSOL.pdf` | `ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7` |
| MWG | `MWG_2024Q4_CONSOL` | `data/raw/pdfs/MWG/MWG_2024Q4_CONSOL.pdf` | `70ec317e9e633c740b8e5daefea5c533b2475910b5c4c1e22d00ed5e196550d4` |
| TCB | `TCB_2024Q4_CONSOL` | `data/raw/pdfs/TCB/TCB_2024Q4_CONSOL.pdf` | `9d63c3df8567e8db0e90128b069630e7ea5b48a56a8f008a54a4a150942a1765` |
| VCB | `VCB_2024Q4_CONSOL` | `data/raw/pdfs/VCB/VCB_2024Q4_CONSOL.pdf` | `2f1c19900827b939f4beef52d4ebc83d33651302fc0a220d42ee8b5f9eccdaa4` |

> Cập nhật 09/12/2026: bản `MWG_2024Q4_CONSOL.pdf` trên máy hiện tại là `d7db02e...`
> (28.304.184 bytes), không phải `70ec317...`. Bản gốc URL được lưu tại
> `data/raw/pdfs/MWG/MWG_2024Q4_CONSOL_VERIFIED.pdf`; biên bản
> `data/reference/pilot_pdf_verification_v0.3.json` dùng bản này. Không ghi đè bản cũ.
> VCB 2024Q4 có thêm bản quý IV gốc `VCB_2024Q4_ORIGINAL.pdf` (`842e77ae...`) bên cạnh
> bản năm/kiểm toán `VCB_2024Q4_CONSOL.pdf` (`2f1c1990...`); cả hai được giữ.
> Kho 115 PDF hoàn tất ngày 09/12/2026 — xem [`tv1_pdf_archive_v0.3.md`](tv1_pdf_archive_v0.3.md).

URL nằm trong manifest CSV; PDF không đẩy lên Git. Trên máy khác:

```powershell
python scripts/verify_pilot_pdfs.py --download --write-manifest --strict
node benchmark/phase1/validate.mjs   # kỳ vọng 5/5 local PDF hashes
```

---

## 6. Cách nạp snapshot vào Semantic Layer

```python
import pandas as pd
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.semantic import get_metric

cells, sources, vn30 = load_reference_tables()
facts = pd.read_csv("data/reference/tv4_evidence_fact_financials_v0.1.csv")
store = build_fact_store(facts, vn30, keep_only=True,
                         tickers=["FPT", "HPG", "MWG", "TCB", "VCB"])

roe = get_metric(store, "roe_total", "MWG", "2024Q4", as_of="2026-11-22")
```

Dựng lại snapshot và chạy test:

```powershell
$env:PYTHONPATH='src'
python -m fin_assistant.etl.pilot_snapshot
python -m pytest -q tests/etl/test_pilot_handoff.py
```

---

## 7. Giới hạn còn lại

- 27 ô do trợ lý chép/OCR, `human_verified_by = null`; Hiền chưa tự đọc lại, TV5 chưa truy
  ngược độc lập. `validate.mjs --gate` vẫn chưa đạt — không tự sửa cờ để "đạt".
- Snapshot 27 ô **không phải** Snapshot 5 năm GĐ2; chưa đủ cho 100 mẫu phân tầng.
- Ca P28 (che ô VCSH đầu kỳ MWG) chỉ đúng với fixture `withhold_mwg_opening_equity`;
  snapshot đầy đủ có ô đó và trả ROE bình thường.
- `net_revenue` 9T/2024 (P30) = FY − Q4 trên ô có sẵn, không có ô `YTD Q3` riêng.

---

## 8. Script sinh lại TV4 (tham khảo)

```powershell
node benchmark/phase1/build.mjs      # questions/gold/cells/fixtures/manifest + PILOT_VA_GOLD.md
node benchmark/phase1/audit.mjs      # kiểm chứng BigInt + assistant_audit.json
node benchmark/phase1/validate.mjs   # 30 câu, 27 ô, 6 cặp, 5/5 hash
node benchmark/phase1/export-evaluation.mjs
```

`build.mjs` không tạo lại `review_register.json`; sau khi đổi artifact phải cập nhật hash
trong `review_register.json` và `HIEN_APPROVAL.md` như đã làm ngày 30/11/2026.
