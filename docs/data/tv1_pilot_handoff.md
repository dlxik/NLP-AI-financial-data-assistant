# Bàn giao dữ liệu pilot & thống nhất schema đầu vào (TV1 → TV2)

| | |
|---|---|
| **Ngày** | 30/11/2026 |
| **Người bàn giao** | Chi — TV1 (Data & ETL) |
| **Phối hợp** | Cúc — TV2 (Semantic Layer & B0/C), đã ủy quyền toàn quyền chốt bộ mã/schema đầu vào |
| **Phạm vi** | Giai đoạn 1 → mã dùng chung cho Giai đoạn 2; **không** thay Gold, PDF gốc hay quy tắc chấm của TV4/TV5 |

---

## 1. Ba quyết định đã chốt

1. **Bộ 5 mã pilot thống nhất:** `FPT`, `HPG`, `VNM`, `VCB`, `CTG` (3 phi tài chính + 2 ngân hàng).
   Đây là bộ mà TV4 đã dùng cho 30 câu và 5 PDF nguồn đã đối chiếu hash. `MWG`/`TCB` lui lại thành mã `KEEP` thường, không còn cờ `is_pilot`.
2. **ROE trong pilot:** giữ nguyên định nghĩa của Gold TV4 — **tổng LNST / bình quân tổng VCSH (gồm lợi ích cổ đông không kiểm soát)**, kỳ `TTM@2024-12-31`, gọi là `roe_total`.
   `roe_ttm` chính thức của TV2 (LNST/VCSH **thuộc cổ đông mẹ**) **giữ nguyên**, không bị đổi. Hai chỉ số tồn tại song song và được ghi rõ tên trong kết quả; TV5 chấm `roe_total` theo Gold đã có.
3. **Schema đầu vào:** TV1 tiếp tục xuất `fact_financials` (long format, `report_version` dạng chữ, `consolidation_scope`); TV2 nhận qua adapter `fin_assistant.etl.semantic_adapter` chuyển sang `FactStore`. **Không sửa Gold, không sửa `FactStore`** — adapter là điểm chuyển đổi duy nhất, có test.

---

## 2. Hiện vật bàn giao

| Hiện vật | Đường dẫn | Ghi chú |
|---|---|---|
| Danh mục VN30 đóng băng + cờ pilot | `data/reference/vn30_constituents_2026-11-27.csv` | 30 mã; 5 mã có `is_pilot=true` |
| Manifest 115 báo cáo need-collect | `data/reference/pilot_pdf_manifest_2021_2026.csv` | Có `pdf_url`, `expected_sha256`; 5 dòng `VERIFIED`, 110 `PENDING` |
| Biên bản đối chiếu PDF | `data/reference/pilot_pdf_verification.json` | 5/5 hash khớp ngày 30/11/2026 |
| PDF nguồn (5 file) | `data/raw/pdfs/<TICKER>/<source_report_id>.pdf` | **Không commit** (bản quyền/dung lượng). Bản sao để chạy `validate.mjs`: `benchmark/phase1/sources/` |
| 27 ô số gốc đã chép tay | `benchmark/phase1/source_cells.json` | TV4; `human_verified_by = null` — chưa có người tự đọc lại |
| **Snapshot pilot 27 dòng** | `data/reference/pilot_fact_financials_v0.1.csv` | `fact_financials` long format, đã chuẩn VND, có `source_ref` tới trang/dòng PDF |
| Script dựng snapshot | `src/fin_assistant/etl/pilot_snapshot.py` | Tái tạo byte-for-byte từ 27 ô nguồn |
| Adapter TV1 → TV2 | `src/fin_assistant/etl/semantic_adapter.py` | `build_fact_store(...)`, `to_fact_store_facts(...)`, `to_fact_store_companies(...)` |
| Script tải/kiểm PDF | `scripts/verify_pilot_pdfs.py` | `--download`, `--write-manifest`, `--strict` |
| Test tích hợp | `tests/etl/test_pilot_handoff.py`, `tests/etl/test_semantic_integration.py` | 12 test; khớp 17 số liệu Gold + 7 ROE + ca thiếu/thiếu VCSH |

---

## 3. Ánh xạ schema đầu vào (TV1 → `FactStore`)

| `fact_financials` (TV1) | `FactStore` (TV2) | Quy tắc trong adapter |
|---|---|---|
| `ticker` | `ticker` | Viết hoa, bỏ khoảng trắng |
| `entity_group` = `non_financial`/`bank` | `companies.group` | Lấy trực tiếp; lọc `keep_status == KEEP` |
| `consolidation_scope` = `consolidated`/`parent` | `scope` = `consolidated`/`separate` | `parent → separate` |
| `report_version` = `original`/`reviewed`/`audited`/`restated` | `report_version` = 1/2/3/4 | Bảng `REPORT_VERSION_TO_INT`; số nguyên đã có thì giữ nguyên |
| `period_type` = `FY` | `YTD` (flow) hoặc `Q` (stock), `fiscal_quarter = 4` | `FactStore` chỉ nhận `Q`/`YTD`, quý 1..4 |
| `item_code` (TV1) | `item_code` (TV2) | Bảng dưới đây |
| `is_restated`, `derived_from` | cùng tên (tùy chọn) | `NaN → ""`/`False` |
| `fact_id`, `item_name_vi`, `statement_type`, `period_start`, `period_end`, `source_report_id`, `ingested_at` | — | TV2 không đọc; vẫn giữ trong snapshot TV1 để truy vết |

**Ánh xạ mã khoản mục**

| TV1 | TV2 | Nhóm |
|---|---|---|
| `net_revenue` | `IS.NET_REVENUE` | phi tài chính |
| `gross_profit` | `IS.GROSS_PROFIT` | phi tài chính |
| `net_income_total` | `IS.NPAT` | cả hai |
| `net_income_parent` | `IS.NPAT_PARENT` | cả hai |
| `total_assets` | `BS.TOTAL_ASSETS` | cả hai |
| `total_liabilities` | `BS.TOTAL_LIABILITIES` | phi tài chính |
| `equity_total` | `BS.EQUITY_TOTAL` | cả hai |
| `nci` | `BS.NCI` | cả hai |
| `equity_parent` | `BS.EQUITY_PARENT` | cả hai |
| `bank_interest_income` | `IS.BANK_INTEREST_INCOME` | ngân hàng |
| `net_interest_income` | `IS.BANK_NII` | ngân hàng |
| `total_operating_income` | `IS.BANK_TOI` | ngân hàng |

Ngân hàng **không có** `net_revenue` ở cả hai schema; `get_metric(..., "net_revenue", "VCB"/"CTG")` trả `needs_clarification` + `bank_no_net_revenue` và **không đọc ô số nào**.

---

## 4. Quy ước số liệu trong snapshot pilot

- **27 dòng, 5 mã, kỳ 2023Q4 / FY2023 / 2024Q4 / FY2024.** Không có ô Q1–Q3 2024; không tự suy ra thêm (R7).
- Đơn vị: gốc `million_VND` (VCB, CTG) được nhân 1.000.000; mọi `unit = "VND"`.
- `as_of_date` = `2026-11-22` (ngày TV4 lấy bằng chứng / `question_date`) — mốc công bố bảo thủ, không rò rỉ số liệu tương lai. Khi có ngày công bố chính thức từ IR, cập nhật riêng từng ô trong manifest PDF rồi dựng lại snapshot.
- `report_version`: `original` cho BCTC quý chưa kiểm toán; `audited` cho báo cáo năm của VCB. Chỉ ô `VCB` đầu kỳ 2023 ghi `(restated)` mới mang `is_restated = True`.
- `source_ref` = `<file PDF>#page=<trang PDF>;row=<dòng BCTC>;column=<cột>`; ghép được ngược về `source_cells.json` và PDF đã kiểm hash.
- `roe_total` tại `2024Q4` = `IS.NPAT` (dòng `YTD` cả năm) / bình quân `BS.EQUITY_TOTAL` tại `2023Q4` và `2024Q4` (quy tắc R5, 2 điểm). `roe_total` được khai báo là chỉ số **không chính thức** (`official=False`) trong danh mục để phân biệt với 14 chỉ số GĐ2.

---

## 5. PDF nguồn đã bàn giao

| Mã | `source_report_id` | File local (ignored) | SHA-256 (đã khớp) |
|---|---|---|---|
| CTG | `CTG_2024Q4_CONSOL` | `data/raw/pdfs/CTG/CTG_2024Q4_CONSOL.pdf` | `4ce6c7aa1d95f46d912e317eb2ef3fe79bd2450fa4812e2409e182ff5a7cf279` |
| FPT | `FPT_2024Q4_CONSOL` | `data/raw/pdfs/FPT/FPT_2024Q4_CONSOL.pdf` | `e840b0c6aec6af70d1a225ee9e173e7f038f15746612bf744d5727274c2aab90` |
| HPG | `HPG_2024Q4_CONSOL` | `data/raw/pdfs/HPG/HPG_2024Q4_CONSOL.pdf` | `ea32528aa5b353b4d93b261596e03fe0be5bff36ebc4e708d51a456abc3b2af7` |
| VCB | `VCB_2024Q4_CONSOL` | `data/raw/pdfs/VCB/VCB_2024Q4_CONSOL.pdf` | `2f1c19900827b939f4beef52d4ebc83d33651302fc0a220d42ee8b5f9eccdaa4` |
| VNM | `VNM_2024Q4_CONSOL` | `data/raw/pdfs/VNM/VNM_2024Q4_CONSOL.pdf` | `5edd44832a8fb39a67fe4b8f485abc3f1ff26ee359825a0d3cb4c6262ae1895d` |

URL đầy đủ nằm trong manifest CSV; file PDF **không đẩy lên Git**. Để tái lập trên máy khác:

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
facts = pd.read_csv("data/reference/pilot_fact_financials_v0.1.csv")
store = build_fact_store(facts, vn30, keep_only=True,
                         tickers=["CTG", "FPT", "HPG", "VCB", "VNM"])

roe = get_metric(store, "roe_total", "HPG", "2024Q4", as_of="2026-11-22")
# roe.value ≈ 0.1105371238  (Gold TV4: 11.05371238%)
```

Để dựng lại snapshot từ 27 ô gốc:

```powershell
$env:PYTHONPATH='src'
python -m fin_assistant.etl.pilot_snapshot
python -m pytest -q tests/etl/test_pilot_handoff.py
```

---

## 7. Giới hạn chưa xử lý (vẫn chờ cổng GĐ1/GĐ2)

- 27 ô đã chép bởi trợ lý, `human_verified_by = null`; TV5 chưa truy ngược độc lập và Hiền chưa tự đọc lại từng ô. Không coi đây là Gold đã kiểm chứng người.
- Snapshot pilot **không phải** Snapshot 5 năm của GĐ2; chưa đủ dữ liệu chạy 100 mẫu phân tầng hay ROE 5 điểm.
- `net_revenue` 9T/2024 (P30) tính từ `FY − Q4` trên ô có sẵn; không có ô `YTD Q3` riêng trong schema pilot.
- Ca P28 (thiếu VCSH đầu kỳ VNM) chỉ đúng khi dùng fixture `withhold_vnm_opening_equity` của TV4; snapshot đầy đủ ở trên có ô đó và trả ROE bình thường.
- B0/C, Output Contract và bộ chấm TV5 vẫn cần adapter riêng (xem `docs/reports/integration-review.md`, mục TV2/TV3/TV5).
