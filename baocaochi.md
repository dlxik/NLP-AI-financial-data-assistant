# Báo cáo cá nhân TV1 (Chi) — Data & ETL

- Người lập: Chi (TV1 – Data & ETL Engineer)
- Ngày lập: 2026-12-29
- Phạm vi báo cáo: công việc TV1 thực hiện trong workspace local `D:\NLP\NLP-AI-financial-data-assistant` (repo `NLP-AI-financial-data-assistant`, nhánh `main`) và các gói handoff local trong `runs/` (gitignored).
- Nguyên tắc: chỉ báo cáo dựa trên bằng chứng có trong repo/local; không suy diễn nguồn/cell; không sửa Snapshot/Gold đang khóa.

## 1. Vai trò và mục tiêu

Theo `kehoach.md`, TV1 chịu trách nhiệm: nguồn dữ liệu, danh sách VN30 đủ điều kiện, schema `fact_financials`, quy đổi YTD→Q, quản lý `as_of_date` & `report_version`, đóng băng Snapshot; hỗ trợ QA nguồn, xuất format phụ trợ cho thí nghiệm, và đóng gói data release/tài liệu tái tạo.

Mục tiêu xuyên suốt:
- Dữ liệu tài chính có cấu trúc, truy vết được nguồn gốc.
- Snapshot có version/hash/manifest, tái tạo được.
- Tách rõ dữ liệu gốc – dữ liệu dẫn xuất – dữ liệu phục vụ đánh giá.
- Hỗ trợ các phương pháp A/B1/C/D có cùng “nguồn sự thật” dữ liệu.

## 2. Đầu việc đã triển khai, cách làm và kết quả

### 2.1. Chốt phạm vi VN30 và chính sách dữ liệu

**Cách làm**
- Chốt danh mục VN30 theo ngày hiệu lực 2026-11-27 (`data/reference/vn30_constituents_2026-11-27.csv`, `configs/vn30_companies.json`).
- Áp quy tắc đủ điều kiện: tối thiểu 8 quý dữ liệu; ngoại lệ tối đa 1 mã thiếu tối đa 1 quý được nêu rõ.
- Loại mã không đủ điều kiện theo kế hoạch: BVH, SSI, TCX, VPL.

**Kết quả**
- 26 mã `KEEP` (15 phi tài chính + 11 ngân hàng): ACB, BID, BSR, CTG, FPT, GAS, GVR, HDB, HPG, MBB, MCH, MSN, MWG, POW, SAB, SSB, STB, TCB, VCB, VHM, VIB, VIC, VJC, VNM, VPB, VRE.
- 4 mã loại: BVH, SSI, TCX, VPL.
- Tài liệu: `docs/data/tv1_vn30_selection_and_pilot.md`, `docs/data/tv1_data_licensing_review.md`.

### 2.2. Thiết kế schema `fact_financials` và chuẩn hóa dữ liệu

**Cách làm**
- Thiết kế schema long-format `fact_financials` (nguồn sự thật), có khóa composite, kiểu dữ liệu, provenance (`source_type/source_ref/source_report_id/as_of_date/report_version/is_restated/derived_from`).
- Chuẩn hóa đơn vị VND số nguyên (`value int64`, `scale=1`, `currency=VND`), kỳ (`Q/YTD/FY`), phạm vi hợp nhất (`consolidated/parent`), nhóm (`bank/non_bank`).
- Dẫn xuất có provenance: `equity_parent = equity_total - nci`; `total_operating_income` ngân hàng theo ETL bank specs.
- Adapter TV1 -> TV2: `src/fin_assistant/etl/semantic_adapter.py` (map item code, map scope/report_version, chuẩn hóa FY cho FactStore).

**Kết quả (code/tài liệu)**
- Code: `src/fin_assistant/etl/schema.py`, `src/fin_assistant/etl/normalize.py`, `src/fin_assistant/etl/semantic_adapter.py`, `src/fin_assistant/etl/vn30_etl.py`, `src/fin_assistant/etl/snapshot.py`.
- Tài liệu: `docs/data/tv1_fact_financials_schema.md`, `docs/data/tv1_data_definition_and_rebuild.md`.

### 2.3. ETL và build snapshot

**Cách làm**
- ETL từ nguồn VCI/cache (`data/raw/vci_cache/`, local) qua `src/fin_assistant/etl/vn30_etl.py`.
- Build snapshot bằng script: `scripts/build_vn30_snapshot.py` (v1.0), `scripts/build_phase4_snapshot.py` (v2.0), export/release artifacts bằng `scripts/export_tv1_release_artifacts.py`.
- Kiểm tra nội bộ: `scripts/check_tv5_snapshot_internal.py`.
- Chốt manifest/hash SHA-256 cho file dữ liệu; không commit dữ liệu gốc/API cache/PDF do policy bản quyền (`data/` gitignored).

**Kết quả snapshot (theo manifest local/tracked)**

| Snapshot | Vai trò | Phạm vi | Fact rows | Wide rows | Raw rows | Manifest/hash |
|---|---|---|---:|---:|---:|---|
| v1.0 | Frozen baseline GĐ2/GĐ3 | 26 mã, 2020Q1..2026Q3 + FY2020..FY2025 | 9,582 | 858 | 9,438 | `data/reference/snapshot_v1.0_manifest.json` (fact sha `f883d64e...`) |
| v2.0 | Post-hoc research view cho đối chứng Dev GĐ4 | dựng từ v1.0 đã pin hash + quarantine | 9,578 | 868 | - | `data/reference/snapshot_v2.0_manifest.json` SHA-256 `1bf32fe1...` |
| v3.0 | Phase 4 snapshot (local) | 26 mã, cùng phạm vi thời gian | 10,659 | 858 | 9,801 | `data/snapshots/v3.0/manifest_v3.0.json` SHA-256 `c0b85a81...` |

Ghi chú: v2.0 quarantine 4 fact theo audit (`version_mismatch/source_unverified/quarantined_input`) — ghi rõ trong manifest v2.0.

### 2.4. QA nguồn, locator, đối chiếu cell

**Cách làm**
- Đối chiếu mẫu 100 giá trị phân tầng (TV5 protocol) và hỗ trợ locator nguồn: `docs/qa/audit-100-sampling-protocol.md`, `docs/qa/tv1-100-sample-locator-support.md`.
- Rà/đối chiếu 26+4 cell Phase 4: `docs/qa/phase4-26-4-cell-reconciliation.md`, `data/reference/phase4_26_4_cell_reconciliation_v1.json`.
- Chuẩn bị gói 52 report ID (TV1/TV4 handoff): xác minh PDF/hash/manifest, không suy diễn locator cell khi chưa có bằng chứng.
- Điền locator cho 91 fact_id theo yêu cầu Linh (TV5): `runs/tv5-audit/chi-batches-20261225-audit-v3-locator-filled.csv`.

**Kết quả**
- Hồ sơ 52 báo cáo (local handoff): **52/52 report ID verified**, **38 PDF unique** có hash, **0 source_unverified mức report**. Manifest/index/sha có trong `runs/phase4/tv4-v1/handoff/tv1-52-reports/`.
- CSV locator 91 fact_id (local): 91/91 có `pdf_page`, 90/91 có line, 91/91 có `column_date`, 90/91 có value/unit; `printed_page` để trống (chưa xác nhận độc lập). Bản sửa cuối: SHA-256 `443ed34b...` (sửa encoding `triệu VND` + nhãn `snapshot_as_of` trong note 2 dòng; không đổi số liệu/fact_id/as_of_date/locator).
- Kết luận 5 ô source_unverified (đã ghi `docs/qa`/local conclusion): 2 CTG FY2022 = source_unverified (version/source mismatch, không sửa snapshot/gold); 2 STB NCI = accepted convention "-"=0; 1 STB FY2023 net_income_parent = accepted proxy TM24 p.70.
- Linh (TV5) xác nhận H416/H432: chấm theo Snapshot/Gold khóa, không dùng như xác nhận PDF gốc cho 2 ô CTG mismatch.

### 2.5. Hỗ trợ format phụ trợ GĐ3 (B1/D) và release artifacts

**Cách làm**
- Viết script xuất gói: `scripts/export_tv1_release_artifacts.py`.
- B1: copy raw statements thành `b1_raw_<version>.csv` (CSV thô cho Method B1).
- D: build DuckDB từ fact_financials + companies (`build_duckdb_from_facts`) thành `d_duckdb_<version>.duckdb`.
- Sinh `release_artifacts_<version>.json` (hash/rows/notes).
- Xuất semantic schema audit JSON/CSV từ code (`src/fin_assistant/semantic/catalog.py`) để TV2/QA kiểm toán.

**Kết quả**
- Local artifacts (gitignored) cho v3.0: `b1_raw_v3.0.csv` (9,801 rows, sha `2cf52a8...`), `d_duckdb_v3.0.duckdb` (fact_financials 10,429 rows normalized, companies 26), `release_artifacts_v3.0.json`.
- TV3 (Lanh) đã kiểm trực tiếp: SHA-256 và số dòng khớp manifest; B1/D dùng được với định dạng hiện tại; D chạy query read-only trên `fact_financials` và `companies`, không cần bảng wide (ghi nhận `docs/data/tv1_data_definition_and_rebuild.md` mục 6.1).
- Semantic schema audit (tracked): `data/reference/semantic_schema_audit_v1.json` + `.csv`; TV2 (Cúc) xác nhận đủ trường cho kiểm toán/release; đã bổ sung `R4` cho `roe_total` theo feedback TV2.

### 2.6. Data release / tài liệu tái tạo / bàn giao khóa

**Cách làm**
- Viết tài liệu định nghĩa dữ liệu sạch + rebuild guide + edge-case log: `docs/data/tv1_data_definition_and_rebuild.md`.
- Viết biên bản bàn giao khóa TV1: `docs/qa/tv1-lock-handoff-20261228.md`.
- Cập nhật checklist gate: `docs/qa/phase4-dev-gate-handoff-20261227.md` (mục Chi TV1 tick xong).

**Kết quả**
- Có hướng dẫn tái tạo v1.0/v2.0, export B1/D, quy ước schema, và nhật ký ca biên.
- Commit chính (local evidence): `34837f1` (export script + rebuild guide + semantic schema audit), `534735e`/`86e6bff` (sửa theo TV2), `12d62d9` (tick TV1 gate checklist), `1389d30` (R4 roe_total + TV2 xác nhận), `911a9fa` (TV1 lock handoff).

## 3. Kết quả định lượng (tóm tắt)

- Mã VN30 dùng: 26/30 (loại BVH, SSI, TCX, VPL).
- Chu kỳ snapshot: 2020Q1..2026Q3 + FY2020..FY2025.
- Snapshot: v1.0 (9,582 fact / 858 wide / 9,438 raw), v2.0 (9,578 fact / 868 wide, 4 quarantined facts), v3.0 (10,659 fact / 858 wide / 9,801 raw).
- Hồ sơ nguồn 52 report ID: 52/52 verified, 38 PDF unique, 0 source_unverified mức report.
- Locator CSV 91 fact_id: 91 có pdf_page/column_date, 90 có line/value/unit; `printed_page` chưa xác nhận độc lập.
- Exception đã chốt: 2 CTG FY2022 source_unverified (version mismatch), 3 STB accepted (2 NCI convention, 1 proxy mapping note), 6 bank total_liabilities missing do giới hạn ETL/catalog snapshot khóa.

## 4. Đối chiếu với 3 bài báo

> Đối chiếu theo vai trò TV1 (Data/ETL/evaluation-data layer), không so sánh điểm model end-to-end vì TV1 không chạy mô hình trả lời câu hỏi.

### 4.1. TAT-QA (Zhu et al., 2021)

**Điểm bài báo nhấn mạnh:** benchmark hỏi đáp tài chính thực tế cần kết hợp bảng + văn bản, suy luận số/logic, và đánh giá tách biệt retrieval/generation/numeric reasoning.

**Phần TV1 đã đáp ứng**
- Tổ chức dữ liệu bảng tài chính có cấu trúc (long/wide/raw) + manifest/hash + provenance, giúp tách lỗi dữ liệu khỏi lỗi model.
- Có QA nguồn/locator/cell reconciliation và ghi nhận `source_unverified` thay vì suy diễn.
- Chuẩn hóa đơn vị/kỳ/scope giúp phần numeric reasoning của pipeline có đầu vào nhất quán.

**Khoảng cách**
- TAT-QA là benchmark có gold QA + đánh giá retrieval/generation; TV1 chỉ mới đóng góp lớp dữ liệu/nguồn/đối chứng, chưa phải benchmark QA hoàn chỉnh.
- Chưa có lớp evidence table-text liên kết câu hỏi (TV1 mới ở mức source/locator/cell evidence).

### 4.2. FinLLMs (Lee et al., 2024/2025 survey)

**Điểm bài báo nhấn mạnh:** LLM tài chính dễ hallucination; cần dữ liệu chuyên biệt, benchmark phù hợp, và kết nối hệ thống/tool/data để tăng độ tin cậy.

**Phần TV1 đã đáp ứng**
- Cung cấp “ground truth data layer” nội bộ: snapshot khóa, schema, provenance, manifest, kiểm tra nguồn.
- Hỗ trợ các hướng dùng dữ liệu có kiểm soát: B1 (raw CSV) và D (DuckDB read-only) + artifacts tái tạo.
- Ghi rõ ca biên/ngoại lệ (version mismatch, missing fields, convention) để giảm rủi ro diễn giải sai.

**Khoảng cách**
- Chưa có pipeline tự động cập nhật dữ liệu real-time/news/multimodal như các hệ thống FinLLM production-oriented.
- Phạm vi dữ liệu còn hẹp (VN30 26 mã, 1 thị trường, lịch sử giới hạn).

### 4.3. BizFinBench (Lu et al., 2025)

**Điểm bài báo nhấn mạnh:** benchmark tài chính nên đa nhiệm, có bối cảnh thực tế, có chất lượng dữ liệu kiểm soát (lọc trùng/gây nhiễu/độ khó), và đánh giá theo khả năng business.

**Phần TV1 đã đáp ứng**
- Đóng góp phần nền cho benchmark nội bộ: dữ liệu chuẩn hóa, snapshot khóa, QA nguồn, traceability.
- Có quy trình versioning/quarantine/manifest giúp kiểm soát chất lượng dữ liệu trước khi chấm.
- Có handoff rõ cho TV4/TV5 để audit và khóa.

**Khoảng cách**
- BizFinBench có quy mô lớn, đa dạng tác vụ (reasoning, Q&A, event, tool use...). TV1 chỉ hỗ trợ phần data layer cho benchmark nhỏ của đồ án.
- Chưa có cơ chế contamination control/generation pipeline quy mô lớn; QA còn nhiều bước thủ công.

## 5. Đánh giá: phần Chi làm đã ok chưa?

**Kết luận ngắn:** Phần TV1 đã **đạt mức tốt cho phạm vi đồ án** (đúng vai trò Data/ETL theo kế hoạch), đặc biệt ở tính tái tạo, truy vết nguồn, và kỷ luật snapshot/QA. Chưa phải “hoàn hảo production” vì còn các giới hạn dữ liệu/nguồn đã được ghi nhận.

### Điểm mạnh
- Có schema rõ ràng, validation và quy ước đơn vị/kỳ/scope/provenance.
- Snapshot có manifest/hash, phân phiên bản (v1/v2/v3), có quarantine log.
- Tách bạch dữ liệu khóa và handoff local theo policy bản quyền.
- Có đối chiếu nguồn/cell/locator và kỷ luật “không suy diễn”.
- Có artifacts phục vụ B1/D và tài liệu tái tạo; có xác nhận chéo từ TV3/TV5/TV2.

### Điểm yếu / hạn chế
- 6 ô `total_liabilities` ngân hàng thiếu trong snapshot khóa (giới hạn ETL/catalog) → ảnh hưởng coverage một số chỉ tiêu bank.
- 2 ô CTG FY2022 `source_unverified` do mismatch phiên bản nguồn (BCTC gốc vs cột so sánh năm sau) → cần quyết định mapping A/B ở snapshot phiên bản mới.
- `printed_page` trong CSV locator chưa xác nhận độc lập; một số locator dựa trên review TV4.
- Một số bước QA/đối chiếu còn thủ công, tốn thời gian.
- Phạm vi dữ liệu còn nhỏ (26 mã, 1 thị trường), chưa có cập nhật tự động/liên tục.

### Rủi ro cần quản lý
- Nhầm lẫn giữa “chấm theo Snapshot/Gold khóa” và “xác nhận PDF gốc” (đã có xác nhận H416/H432 nhưng cần giữ ghi chú khi viết báo cáo).
- Tái dùng snapshot sai phiên bản khi đối chứng (cần luôn ghi rõ v2.0/v3.0 + hash).
- Mở rộng bank metrics (như total_liabilities) nếu không chốt schema/policy sẽ làm lệch so với snapshot khóa.

## 6. Việc còn lại (ngoài phần kỹ thuật TV1 đã hoàn thành)

- Hành chính/bàn giao: gửi Hiền/Linh gói `runs/phase4/tv1-handoff-20261227.zip` (+ `.sha256`) và CSV locator bản `443ed34b...` nếu cần gửi riêng.
- Chỉ khi có quyết định nhóm: xử lý mapping CTG FY2022 (A/B) và bổ sung 6 ô bank `total_liabilities` ở **snapshot phiên bản mới** (không sửa bản khóa).
- Chỉ khi được yêu cầu: bổ sung `printed_page` độc lập cho 91 dòng locator.

## 7. Phụ lục bằng chứng (chính)

### Code / script
- `src/fin_assistant/etl/schema.py`
- `src/fin_assistant/etl/normalize.py`
- `src/fin_assistant/etl/semantic_adapter.py`
- `src/fin_assistant/etl/vn30_etl.py`
- `src/fin_assistant/etl/snapshot.py`
- `scripts/build_vn30_snapshot.py`
- `scripts/build_phase4_snapshot.py`
- `scripts/export_tv1_release_artifacts.py`
- `scripts/check_tv5_snapshot_internal.py`

### Data docs / QA / handoff
- `docs/data/tv1_vn30_selection_and_pilot.md`
- `docs/data/tv1_fact_financials_schema.md`
- `docs/data/tv1_snapshot_v1_0.md`
- `docs/data/tv1_data_definition_and_rebuild.md`
- `docs/qa/tv1-100-sample-locator-support.md`
- `docs/qa/phase4-26-4-cell-reconciliation.md`
- `docs/qa/phase4-dev-gate-handoff-20261227.md`
- `docs/qa/tv1-lock-handoff-20261228.md`
- `data/reference/semantic_schema_audit_v1.json`
- `data/reference/semantic_schema_audit_v1.csv`

### Manifest/hash tiêu biểu
- v1.0: `data/reference/snapshot_v1.0_manifest.json` (fact `f883d64e...`, 9582 rows)
- v2.0: `data/reference/snapshot_v2.0_manifest.json` (manifest `1bf32fe1...`, fact `9e299c28...`, 9578 rows)
- v3.0: `data/snapshots/v3.0/manifest_v3.0.json` (manifest `c0b85a81...`, fact `f9c4c035...`, 10659 rows)
- Locator CSV sửa cuối (local): `runs/tv5-audit/chi-batches-20261225-audit-v3-locator-filled.csv` SHA-256 `443ed34b...`

### Ghi chú phạm vi
- Các file trong `runs/` và `data/snapshots/*`/`data/raw*` là local/gitignored theo policy; báo cáo này trích số liệu/hash từ các file đó tại thời điểm lập báo cáo.
