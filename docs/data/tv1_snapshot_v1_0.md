# Snapshot dữ liệu VN30 v1.0 & Tài liệu dữ liệu 3 lớp (TV1 — Giai đoạn 2)

- **Người thực hiện:** Chi — TV1 (Data & ETL Engineer)
- **Phiên bản:** `v1.0`
- **Ngày tạo:** `2026-12-05`
- **Phạm vi:** Toàn bộ **26 mã VN30 đủ điều kiện (`KEEP`)** theo danh mục chốt ngày `2026-11-27` (`15` phi tài chính + `11` ngân hàng; loại `BVH`, `SSI`, `TCX`, `VPL`).
- **Chuỗi thời gian:** `2020Q1..2026Q3` (`27` quý/mã, gồm năm nền 2020 để tính YoY/TTM từ Q1/2021) + `FY2020..FY2025` (`6` năm tài chính kiểm toán/mã).
- **Manifest công khai (SHA-256 & thống kê kiểm toán):** [`data/reference/snapshot_v1.0_manifest.json`](../../data/reference/snapshot_v1.0_manifest.json)

---

## 1. Chính sách lưu trữ & bàn giao (Bản quyền nguồn dữ liệu)

Tuân thủ `kehoach.md` mục 5.1 và [`tv1_data_licensing_review.md`](tv1_data_licensing_review.md) mục 3.2:
- Toàn bộ tệp dữ liệu thực tế sinh ra tại `data/snapshots/v1.0/` và raw cache tại `data/raw/vci_cache/` được `.gitignore` chặn, **không commit lên repository công khai**.
- Repository công khai chỉ lưu: mã nguồn ETL ([`vn30_etl.py`](../../src/fin_assistant/etl/vn30_etl.py)), script dựng lại ([`build_vn30_snapshot.py`](../../scripts/build_vn30_snapshot.py)), manifest SHA-256 công khai ([`snapshot_v1.0_manifest.json`](../../data/reference/snapshot_v1.0_manifest.json)) và bộ test hồi quy.

| Tệp trong `data/snapshots/v1.0/` | Định dạng | Số dòng | SHA-256 | Mục đích sử dụng |
|---|---|---:|---|---|
| `fact_financials_vn30_v1.0.csv` | Long format (CSV) | 9.582 | `f883d64e41e8ae789c956a0a14464994830f56492feb8a3c756b6a68b4b19352` | Nạp vào `FactStore` qua `semantic_adapter.build_fact_store(...)` cho B0, B, C |
| `fact_financials_vn30_v1.0.parquet` | Long format (Parquet) | 9.582 | `e8d3a0b998c5f624133f6e2aec43f70ffc258be1c76580db4f58d452d5d6a297` | Đọc nhanh bằng PyArrow/Pandas |
| `fact_financials_wide_v1.0.csv` | Wide format (CSV) | 858 | `7066cedbf34bd18c35b99b018ca4d85ac695bdc4b9ad4c29830fd7edccc6092e` | Đầu vào cho **Phương pháp A** (LLM sinh code Pandas trên bảng wide chuẩn hóa) |
| `fact_financials_wide_v1.0.parquet` | Wide format (Parquet) | 858 | `761e3fcfa6fd77ccaa3253971e641ef66f102741a4e767388d77bf0fb75a1e9f` | Phiên bản Parquet của bảng wide |
| `raw_statements_v1.0.csv` | Raw VCI fields (CSV) | 9.438 | `65ebc43b20056d034ba05946d68c67a841d74e0a8a2181e262d9cfdf4fe03f58` | Dữ liệu thô chưa chuẩn hóa cho **thí nghiệm phụ B1** |

---

## 2. Tài liệu dữ liệu tách riêng 3 lớp

Kiến trúc dữ liệu được tách bạch theo đúng 3 lớp của [`danh-muc-chi-so-de-xuat.md`](../specs/danh-muc-chi-so-de-xuat.md):

### Lớp 1 — Trường gốc chuẩn hóa (`fact_financials` Long Format)

Mỗi dòng biểu diễn đúng một khoản mục gốc (hoặc khoản mục suy ra sơ cấp tại thân BCTC như `equity_parent`) theo schema [`tv1_fact_financials_schema.md`](tv1_fact_financials_schema.md), đơn vị chuẩn hóa **`VND`**:

- **Nhóm phi tài chính (`15` mã):**
  - `IS` (`flow`): `net_revenue` (`isa3`), `gross_profit` (`isa5`), `net_income_total` (`isa20`), `net_income_parent` (`isa22`).
  - `BS` (`stock`): `total_assets` (`bsa53`), `total_liabilities` (`bsa54`), `equity_total` (`bsa78`), `nci` (`bsa210`), `equity_parent` (suy ra `equity_total - nci`, ghi JSON `derived_from`).
  - `CF` (`flow`): `operating_cash_flow` (`cfa18`), `investing_cash_flow` (`cfa26`), `financing_cash_flow` (`cfa34`).
- **Nhóm ngân hàng (`11` mã):**
  - `IS` (`flow`): `bank_interest_income` (`isb25`), `net_interest_income` (`isb27`), `total_operating_income` (`isb38`), `net_income_total` (`isa20`), `net_income_parent` (`isa22`). **Không tồn tại `net_revenue`** cho nhóm `bank` (khóa cứng trong `validate_fact_dataframe`).
  - `BS` (`stock`): `total_assets` (`bsa53`), `equity_total` (`bsa78`), `nci` (`bsa210`), `equity_parent` (`equity_total - nci`).
  - `CF` (`flow`): `operating_cash_flow` (`cfa18`), `investing_cash_flow` (`cfa26`), `financing_cash_flow` (`cfa34`).
  - **Giới hạn dữ liệu ngân hàng:** Snapshot v1.0/v2.0 không nạp `total_liabilities` (`bsa54`) cho 11 mã bank vì ETL/catalog chưa khai báo mapping; không đồng nghĩa báo cáo nguồn không có số. Trong 4 ô VCB/TCB cuối năm 2023/2024 được rà, VCI và PDF đều có giá trị nhưng Snapshot không có fact. Không tự điền v2.0; nếu bổ sung phải phát hành Snapshot phiên bản mới và rà lại Gold/câu hỏi phụ thuộc, gồm D409/D424.
- **Quản lý thời gian & phiên bản:**
  - `as_of_date`: lấy trực tiếp từ `publicDate` của từng phần báo cáo (`IS`/`BS`/`CF`) trong VCI; fallback theo hạn luật định chỉ dùng nếu thiếu `publicDate` (`0` trường hợp thiếu trong Snapshot v1.0).
  - `report_version` & `is_restated`: `FY` gắn `audited`; quý 1 & 3 gắn `original`; quý 2 gắn `reviewed` nếu độ trễ công bố $\ge 40$ ngày; quý 4 gắn `audited` nếu độ trễ công bố $\ge 55$ ngày; bản công bố trễ $> 120$ ngày gắn `restated` + `is_restated=True`.
  - Quy đổi `YTD → Q`: áp dụng `derive_single_quarter_from_ytd` (chỉ áp dụng cho `flow`, kiểm tra tương thích phiên bản và ghi `derived_from` nếu khuyết quý đơn lẻ).

### Lớp 2 — Chỉ số suy ra (Semantic Layer TV2 qua Adapter)

TV1 **không tự tính** tỷ số tài chính ở lớp lưu trữ; toàn bộ bảng `fact_financials` được nạp qua [`semantic_adapter.build_fact_store`](../../src/fin_assistant/etl/semantic_adapter.py) sang `FactStore` của TV2 để tính 5 chỉ số lớp 2 (`gross_margin`, `net_margin`, `roe_ttm`, `roa_ttm`, `liabilities_to_equity`) kèm bộ quy tắc số liệu khó `R1–R14` và thời gian `T1–T8`.

### Lớp 3 — Phép biến đổi & định dạng phục vụ thực nghiệm (`wide` / `raw`)

- **Bảng Wide (`fact_financials_wide_v1.0`):** Gồm `12` cột định danh/thời gian (`ticker`, `entity_group`, `fiscal_year`, `fiscal_quarter`, `period_type`, `period_label`, `period_start`, `period_end`, `consolidation_scope`, `as_of_date`, `report_version`, `is_restated`) và `15` cột giá trị chuẩn hóa (`VND`).
  - Cột `net_revenue` của mọi dòng `bank` được để `NaN` để Phương pháp A không đọc nhầm sang `net_interest_income`.
  - Khi các phần `IS`, `BS`, `CF` của cùng một quý có `publicDate` khác nhau (`9` trường hợp), `as_of_date` của dòng wide lấy `max(as_of_date)` để tránh rò rỉ dữ liệu chưa công bố.
- **Bảng Raw (`raw_statements_v1.0.csv`):** Giữ nguyên mã trường gốc (`isa3`, `bsa53`, `isb27`...) và nhãn tiếng Việt VCI để chạy thí nghiệm phụ **B1** (so sánh tác động khi LLM đọc dữ liệu thô chưa chuẩn hóa).

---

## 3. Kiểm tra chất lượng & quần thể phục vụ kiểm toán 100 mẫu (TV5)

Kết quả kiểm tra tự động trong `snapshot_v1.0_manifest.json`:
- **Độ phủ VN30:** `26/26` mã đủ `27/27` quý (`2020Q1..2026Q3`) và `6/6` năm (`2020..2025`), không thiếu mã–kỳ nào.
- **Cân đối kế toán phi tài chính (`405` kỳ kiểm tra):** `0` kỳ lệch `total_assets != total_liabilities + equity_total` quá 1 VND (`max_diff = 0.0` VND).
- **Khóa ngân hàng:** `0` dòng wide ngân hàng có `net_revenue` khác `NaN`.
- **Đối chiếu `sum(Q1..Q4)` vs `FY` (`1.158` cặp):** có `430` cặp chênh lệch $> 10$ VND do điều chỉnh kiểm toán cuối năm không hồi tố lại các quý giữa năm trên chuỗi quý; theo quy tắc `T6`, Semantic Layer ưu tiên dòng `FY` (`YTD Q4`) khi hỏi số cả năm / TTM tại Q4 và giữ nguyên số quý đã công bố.
- **Phân bổ quần thể 9.582 dòng cho kiểm toán phân tầng 100 giá trị ([`audit-100-sampling-protocol.md`](../qa/audit-100-sampling-protocol.md)):**
  - Theo ngành: `non_financial` (`5.490`) · `bank` (`4.092`)
  - Theo báo cáo: `IS` (`3.795`) · `BS` (`3.213`) · `CF` (`2.574`)
  - Theo kỳ: `Q` (`8.424`) · `FY` (`1.158`) · `reviewed/audited/restated` (`3.654`)
  - Theo nguồn gốc: trực tiếp (`8.880`) · dẫn xuất `derived` (`702`)

---

## 4. Lệnh tái lập và kiểm tra

```powershell
$env:PYTHONPATH = 'src'
python scripts/build_vn30_snapshot.py --offline --ingested-at 2026-12-05T06:45:31Z
python -m pytest tests/etl -v
```
