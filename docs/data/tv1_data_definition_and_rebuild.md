# TV1 - Định nghĩa dữ liệu sạch, nhật ký ca biên & hướng dẫn tái tạo Snapshot

- **Owner:** Chi (TV1 - Data & ETL)
- **Cập nhật:** 2026-12-26
- **Phạm vi:** gói bàn giao TV1 cho GĐ3/GĐ4 (dữ liệu sạch, B1/D auxiliary formats, tái tạo snapshot, kiểm toán schema semantic).
- **Nguyên tắc:** không sửa Snapshot/Gold đang khóa. Mọi sửa dữ liệu chỉ thực hiện ở phiên bản snapshot mới có manifest/hash riêng.

## 1) Định nghĩa dữ liệu sạch (Data Definition)

### 1.1 Lớp dữ liệu

| Lớp | File mẫu (v3.0) | Mục đích | Ghi chú |
|---|---|---|---|
| Raw statements (thô) | `data/snapshots/v3.0/raw_statements_v3.0.csv` | Đầu vào thí nghiệm phụ **B1** (LLM + CSV thô) | Giữ dạng thô đã chuẩn hóa cột tối thiểu; không lọc theo đáp án benchmark. |
| Fact long (sạch, khóa schema) | `data/snapshots/v3.0/fact_financials_vn30_v3.0.csv` | Nguồn sự thật cho Semantic/QA/tái tạo | Phải qua `validate_fact_dataframe` (TV1 schema). |
| Fact wide | `data/snapshots/v3.0/fact_financials_wide_v3.0.csv` | Đầu vào Method A/bảng wide/DuckDB hỗ trợ | Sinh từ fact long bằng `build_wide_dataframe`. |
| Manifest/hash | `data/reference/snapshot_v3.0_manifest.json` | Kiểm toán tái tạo | SHA-256 + row count + phạm vi + quarantine. |

### 1.2 Schema fact_financials (TV1, bắt buộc)

Nguồn chuẩn: `src/fin_assistant/etl/schema.py` + `docs/data/tv1_fact_financials_schema.md`.

Cột bắt buộc: `fact_id, ticker, exchange, entity_group, fiscal_year, fiscal_quarter, period_type, period_label, as_of_date, report_version, consolidation_scope, statement_type, item_code, item_name, value, unit, currency, scale, is_restated, source_type, source_ref, source_report_id, company_name, item_type, derived_from`.

Ràng buộc chính:
- `period_type` in `{Q,YTD,FY}`; `fiscal_quarter` 1..4 cho Q/YTD, null cho FY.
- `value` là số nguyên VND (`int64`), `unit=VND`, `currency=VND`, `scale=1`.
- `consolidation_scope` in `{consolidated,parent}`; `entity_group` in `{bank,non_bank}`.
- `report_version` in `{original,reviewed,audited,restated,estimate}`.
- `derived_from` là JSON object string hoặc rỗng; dòng dẫn xuất phải có provenance.
- Khóa composite: `(ticker, fiscal_year, fiscal_quarter, period_type, item_code, consolidation_scope, report_version, as_of_date)`.

### 1.3 Quy ước làm sạch / biến đổi

- Chuẩn hóa mã: `ticker` upper-case.
- Kỳ: Q/YTD giữ quý; FY dùng cho năm tài chính (Q4 audited/restated dùng báo cáo năm kiểm toán cùng ngày nguồn theo policy snapshot hiện hành).
- Dẫn xuất: `equity_parent = equity_total - nci`; `total_operating_income = net_interest_income + non_interest_income_components` (theo ETL bank specs; có `derived_from`).
- Scope ngân hàng/phi tài chính theo `configs/vn30_companies.json` và catalog semantic.
- Không nạp suy diễn nguồn trang/dòng/cell vào fact table khi chưa có bằng chứng.

## 2) Snapshot hiện có (trạng thái)

| Version | Vai trò | Nguồn/gốc | Ghi chú |
|---|---|---|---|
| v1.0 | Frozen baseline | VCI/cache + ETL TV1 | Bị khóa cho GĐ2/GĐ3; không sửa. |
| v2.0 | Post-hoc research view | Dựng từ v1.0 đã pin hash | Có quarantine theo audit (xem manifest v2.0). |
| v3.0 | Phase 4 snapshot (26 mã) | Dựng từ v1.0 theo script Phase 4 | Có manifest/hash; dùng cho đánh giá Phase 4. |

Manifest: `data/reference/snapshot_v1.0_manifest.json`, `snapshot_v2.0_manifest.json`; `data/snapshots/v3.0/manifest.json` (local, gitignored).

## 3) Hướng dẫn tái tạo từ nguồn gốc

> Dữ liệu local/API cache/PDF nằm ngoài git (`data/raw*`, `data/snapshots/*`). Cần quyền truy cập nguồn và môi trường Python.

### 3.1 Chuẩn bị môi trường

```powershell
python --version   # >=3.10
python -m pip install -r requirements.txt
# Tuỳ chọn cho Method D export:
python -m pip install duckdb
```

### 3.2 Tái tạo snapshot v1.0 (từ VCI/raw cache)

1. Chuẩn bị cache/raw theo cấu trúc `data/raw/vci_cache/` (hoặc chạy ETL fetch theo policy nguồn nội bộ).
2. Chạy build:
```powershell
python scripts/build_vn30_snapshot.py --output-version v1.0
```
3. Kiểm tra nội bộ:
```powershell
python scripts/check_tv5_snapshot_internal.py
```
4. Đối chiếu manifest/hash sinh ra với `data/reference/snapshot_v1.0_manifest.json` (không ghi đè manifest đã khóa nếu khác biệt ngoài quy trình phát hành).

### 3.3 Tái tạo snapshot v2.0 post-hoc (từ v1.0 đã pin)

```powershell
python scripts/build_phase4_snapshot.py
```
Script kiểm tra hash input v1.0 khớp manifest, áp quarantine đã khai báo, sinh `data/snapshots/v2.0/*` và `manifest.json`. Không dùng để sửa Gold.

### 3.4 Tái tạo gói B1/D + schema audit (GĐ3/GĐ4 TV1)

```powershell
python scripts/export_tv1_release_artifacts.py --version v3.0
```
Sinh local (gitignored): `b1_raw_v3.0.csv`, `d_duckdb_v3.0.duckdb`, `release_artifacts_v3.0.json`.
Sinh tracked (audit): `data/reference/semantic_schema_audit_v1.json`, `data/reference/semantic_schema_audit_v1.csv`.

Ghi chú: DuckDB được dựng từ fact_financials qua adapter TV2 (`to_fact_store_facts`) nên số dòng có thể khác fact TV1 do chuẩn hóa/dedupe FY->Q4; đây là hành vi expected của lớp adapter, không phải sửa dữ liệu nguồn.

## 4) Nhật ký giải trình các ca dữ liệu biên (Edge cases)

| Ca | Trạng thái | Xử lý TV1 | Owner tiếp theo |
|---|---|---|---|
| VCB 2024Q2, TCB 2025Q2 thiếu kỳ trong pilot handoff | Đã ghi nhận | Không nội suy; để thiếu. | TV5/QA khi chọn mẫu |
| Q4 audited/restated dùng nguồn báo cáo năm kiểm toán | Đã áp dụng policy | Ghi `report_version`/`source_report_id`; dùng chung PDF khi cùng nguồn (ghi rõ manifest). | TV5/QA |
| `as_of_date`/`report_version` pilot là ước lượng (giai đoạn pilot) | Lịch sử pilot | Không dùng cho backtest chính thức; snapshot v1+ dùng manifest/policy. | TV1/TV5 |
| GVR 2020Q2 BS `nci` (quarantine v2) | Quarantined ở v2 | Không đưa vào v2; giữ nguyên v1 khóa. | TV1/TV5 nếu phát hành mới |
| GAS 2023Q2 CF `operating_cash_flow` (quarantine v2) | Quarantined ở v2 | Không đưa vào v2. | TV1/TV5 |
| BID FY2024 IS `total_operating_income` (quarantine v2) | Quarantined ở v2 | Không đưa vào v2. | TV1/TV5 |
| CTG FY2022 `92133805d28a8e03` net_income_parent, `99d7c77684a919cf` net_income_total | `source_unverified (version/source mismatch)` | TV1 chốt: snapshot khớp cột so sánh 2022 trong BCTC 2023, không khớp BCTC gốc 2022; **không sửa Snapshot/Gold**. TV5 đã xác nhận H416/H432 chấm theo Snapshot/Gold khóa. | TV5/ETL owner cho mapping A/B ở phiên bản dữ liệu riêng |
| STB 2022Q4 NCI `3b712da0ebea56a7`, STB 2023Q4 NCI `8562b1dd7141c2a5` | `accepted_with_evidence` | Quy ước "-" = không phát sinh/0; có đối chiếu cân đối. | TV5 (đã chốt) |
| STB FY2023 net_income_parent `0b36a52a063d11cb` | `accepted_with_evidence (proxy mapping)` | Khớp giá trị TM24 p.70; ghi chú mapping nhãn. | TV5 (đã chốt), TV2/ETL nếu chuẩn hóa nhãn |
| 6 ô `total_liabilities` ngân hàng thiếu (HDB 2022/2023, VPB 2023/2024, MBB 2024/2025) | Giới hạn ETL/catalog ngân hàng | Không sửa snapshot khóa; cần quyết định schema/scope/policy trước khi bổ sung. | TV1+TV2+TV5 (quyết định), TV1 thực thi ở snapshot mới |
| PDF dùng chung cho nhiều `source_report_id` | Đã ghi rõ | Ghi cùng hash/URL trong manifest delivery. | TV1/QA |
| Locator mức cell | Chỉ khi có bằng chứng | Không suy diễn trang/dòng/cell; điền `source_unverified` khi chưa xác minh. | TV1/TV4/TV5 |

## 5) Bàn giao & phối hợp

- **Cho TV3 (LLM/Sandbox/Demo):** dùng `b1_raw_<version>.csv` cho B1; `d_duckdb_<version>.duckdb` cho D; snapshot CSV/parquet cho A/B/C.
- **Cho TV2 (Semantic):** file `data/reference/semantic_schema_audit_v1.*` là extract audit từ code hiện tại; cần TV2 xác nhận đây là schema semantic dùng cho kiểm toán/release.
- **Cho TV4 (Benchmark):** snapshot khóa + manifest hash; không đổi Gold/Snapshot khi đang chấm.
- **Cho TV5 (Eval/QA):** dùng manifest/hash và nhật ký ca biên; các case `source_unverified`/mapping A/B phải ghi rõ trong biên bản QA.

## 6) Những gì TV1 cần từ thành viên khác (để chốt 100% kế hoạch)

1. **TV2 (Cúc):** xác nhận `data/reference/semantic_schema_audit_v1.json/csv` có đủ trường cần kiểm toán không; nếu cần field bổ sung (vd. mô tả cửa sổ/biến đổi, owner, version semantic) thì trả lời yêu cầu cụ thể để TV1 export lại.
2. **TV3 (Lanh):** đã kiểm trực tiếp gói B1/D v3.0 của TV1. Hai file khớp SHA-256 và số dòng ghi trong manifest. Cả hai dùng được theo định dạng hiện tại qua `--raw-csv` và `--duckdb`.
3. **TV4 (Hiền):** nếu cần hoàn thiện `printed_page` độc lập cho 91 fact_id, gửi mapping `fact_id -> printed_page` hoặc xác nhận TV1 được dùng cột `pdf_page` 1-based làm locator chính.
4. **TV5 (Linh):** (đã chốt H416/H432) chỉ cần phản hồi nếu muốn TV1 bổ sung `printed_page` hoặc đóng gói thêm bằng chứng nào vào biên bản phát hành.
5. **Owner quyết định dữ liệu (TV1+TV2+TV5):** quyết định có mở `total_liabilities` cho bank và xử lý mapping CTG FY2022 A/B ở snapshot phiên bản mới hay không; TV1 chỉ thực thi sau khi có quyết định.

### 6.1 Kết quả kiểm gói B1/D v3.0 của TV3

- **B1.** Runner đọc đủ 9.801 dòng UTF-8. Với câu kiểm tra và cấu hình `qwen2.5:7b`, runner ước lượng 401.149 token gồm phần trả lời, vượt context 8.192. Runner ghi `context_window_exceeded` trước khi gọi model.
- **D.** Runner mở DuckDB chỉ đọc và chạy đúng hai truy vấn SQL cố định qua `fact_financials` (10.429 dòng) và `companies` (26 dòng). Giữ tên bảng, tên cột và đường dẫn đóng gói hiện tại. Ở câu kiểm doanh thu thuần FPT Q4/2024 với `qwen2.5:7b`, bộ kiểm SQL chặn lượt đầu. Sau hai lượt sửa, đầu ra vẫn thiếu `metric` và bị Output Contract từ chối.
- **Manifest giao nhận.** Bản manifest cuối khớp tệp `.sha256` đi kèm. Trên bản TV1 gửi, `outputs.release_manifest` bên trong manifest dẫn tới hash của lần ghi đầu tiên. Exporter từ `534735e` đã bỏ mục tự tham chiếu đó.
