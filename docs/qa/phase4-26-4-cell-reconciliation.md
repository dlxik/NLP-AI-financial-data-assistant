# Đối chiếu 26 ô lệch + 4 ô thiếu GĐ4 với Snapshot v2.0 và PDF nguồn

- **Ngày lập:** 20/12/2026
- **Người thực hiện:** Trợ lý (OpenCode) — đọc PDF/OCR, đối chiếu VCI raw/Snapshot, phân loại nguyên nhân và đề xuất xử lý. **Chưa có xác nhận của người thật.**
- **Trạng thái:** Đã đối chiếu 32 ô gắn cờ trong `benchmark/phase2/source-cells.json`; đợt này **không dựng lại Snapshot**; Snapshot v2.0 và gói bàn giao đã đóng giữ nguyên. Workspace có sẵn ứng viên Snapshot v3.0 cùng thay đổi ETL chưa được ghi nhận phê duyệt; hash artifact được kiểm tra riêng, không coi đây là quyết định phát hành.
- **JSON chi tiết từng ô:** [`data/reference/phase4_26_4_cell_reconciliation_v1.json`](../../data/reference/phase4_26_4_cell_reconciliation_v1.json)
- **Đối chiếu Snapshot có thể chạy lại:** [`benchmark/phase2/check_snapshot.py`](../../benchmark/phase2/check_snapshot.py) xác nhận trạng thái so Snapshot (48 khớp / 28 `version_mismatch` / 4 thiếu trước khi xét đính chính benchmark). JSON bên dưới lưu bằng chứng PDF, hash đầu vào và kết luận từng ô. Script tự động tái lập phần OCR/đối chiếu PDF không có trong workspace hiện tại; phần đó là biên bản kiểm tra thủ công của trợ lý, chưa được người thật xác nhận.
- **Liên quan:** [`benchmark/phase2/source-cells.json`](../../benchmark/phase2/source-cells.json), [`benchmark/phase2/README.md`](../../benchmark/phase2/README.md), [`docs/qa/phase4-posthoc-v2.md`](phase4-posthoc-v2.md), [`data/reference/snapshot_v2.0_manifest.json`](../../data/reference/snapshot_v2.0_manifest.json)

## 1. Kết luận ngắn

- Bộ 80 ô benchmark hiện có **48 ô khớp, 28 ô `version_mismatch`, 4 ô `no_direct_observation`**. 32 ô được gắn cờ review trong `source-cells.json` gồm đúng 28 ô lệch + 4 ô thiếu.
- Kiểm tra trực tiếp 5 PDF nguồn cố định (text layer với VCB; OCR/ảnh crop với HPG, FPT, MWG, TCB):
  - **29/32 ô** giá trị benchmark lưu khớp chính PDF nguồn.
  - **3 ô HPG lưu sai giá trị so với PDF**: 2 ô HPG năm 2023 (`HPG_npat23`, `HPG_npat_parent23`) và 1 ô HPG năm 2024 (`HPG_npat_parent24`). Đây là **lỗi chép benchmark**, không phải lỗi dữ liệu Snapshot v2.0.
  - Sau khi tính theo giá trị PDF đúng: 32 ô = **2 ô khớp** (2 ô HPG 2023 sau đính chính) + **26 ô khác phiên bản báo cáo** + **4 ô thiếu**.
- Trong 26 ô còn lệch sau đính chính benchmark: **16 ô thuộc năm 2024** (Snapshot dùng bản kiểm toán `audited`, PDF benchmark là bản quý 4/2024 chưa kiểm toán `quarterly_unaudited`) và **10 ô BS thuộc năm 2023** (Snapshot dùng bản 2023Q4 gốc `original`, PDF benchmark dùng số so sánh đã kiểm toán/restated, khớp VCI `years` 2023).
- **4 ô thiếu** là `total_liabilities` (`bsa54`) của VCB, TCB cuối năm 2023 và 2024. VCI có đủ giá trị `bsa54`, PDF xác nhận đúng, nhưng Snapshot v2.0 không có dòng vì `BANK_SPECS` và catalog chưa map/catalog hóa `total_liabilities` cho ngân hàng. Đây là **lỗ hổng ETL/catalog ngân hàng**, không phải VCI thiếu dữ liệu hay Snapshot ghi sai số.
- **Không có giá trị số hiện có nào của Snapshot v2.0 mâu thuẫn với nguồn VCI và phiên bản đã ghi.** Vì vậy theo điều kiện chỉ dựng Snapshot mới khi xác nhận dữ liệu v2.0 sai, **chưa dựng Snapshot v3**; phạm vi v3 (nếu muốn mở rộng ngân hàng hoặc nạp BS năm/restated) cần người thật quyết định trước.

> Quy ước: số VND trong tài liệu dùng dấu chấm phân cách hàng nghìn; JSON lưu chuỗi số không phân cách. Chênh lệch là `Snapshot v2.0 − PDF đã kiểm chứng`.

## 2. Quan hệ với thống kê "26 ô lệch + 4 ô thiếu" của Hiền

- Thống kê của Hiền trong `origin/main:docs/qa/tv4-gd4-ban-giao.md` dựa trên **60 ô duy nhất của 40 câu số trong Test** (sinh từ `chi.json`): **30 khớp, 26 khác, 4 thiếu**. `chi.json` và gói Test/keeper riêng tư không có trong workspace hiện tại.
- Bộ review 32 ô của `benchmark/phase2/source-cells.json` (từ 80 ô benchmark công khai) là **superset gần nhất**:
  - Toàn bộ 80 ô chỉ có đúng 4 ô `no_direct_observation`, trùng số lượng với 4 ô thiếu Hiền báo cáo (VCB/TCB `total_liabilities` 2023 và 2024).
  - Trong 28 ô lệch của bộ 80 ô, theo báo cáo có 26 ô nằm trong 60 ô Test; **không xác định được chính xác 2 ô lệch nào nằm ngoài 60 ô Test** khi chưa có `chi.json` hoặc danh sách ô Test.
- Sau khi đính chính 3 ô HPG, bộ 32 ô còn 26 lệch + 4 thiếu; con số này **trùng số lượng** với báo cáo Hiền nhưng **khác cơ sở**: 32 ô benchmark đã đính chính so với 60 ô Test chưa đính chính. Không đồng nhất danh tính ô giữa hai bộ khi chưa có `chi.json`.

| Bộ đếm | Nguồn | Khớp | Khác | Thiếu |
|---|---|---:|---:|---:|
| 80 ô benchmark | `source-cells.json` + `check_snapshot.py` hiện tại | 48 | 28 | 4 |
| 32 ô gắn cờ review | `snapshot_comparison_review` | — | 28 | 4 |
| 32 ô sau kiểm chứng/đính chính PDF (không sửa file khóa) | Báo cáo này | 2 | 26 | 4 |
| 60 ô Test của Hiền | `origin/main` (chưa có `chi.json` local) | 30 | 26 | 4 |

## 3. Nguồn, chính sách và phương pháp kiểm tra

- **Snapshot so sánh:** `data/snapshots/v2.0/fact_financials_vn30_v2.0.csv` — 9.578 dòng; SHA-256 `9e299c28f7fccb73a552b8885887cb146b240e29cff721d0b3b6b34dfcc1765e` (khớp manifest công khai).
- **Chính sách chọn nguồn của v2.0:** `latest published as_of_date <= question_date; latest report_version breaks ties`; ngày hỏi dùng cho đối chiếu là `2026-11-29`. Phạm vi công bố: góc nhìn hậu kiểm từ các bản công bố hiện có trong v1.0.
- **Ba nhóm phiên bản cần phân biệt:**
  - `quarterly_unaudited`: BCTC quý 4/2024 chưa kiểm toán (benchmark PDF của HPG/FPT/MWG) hoặc số quý cũ.
  - `audited`: BCTC năm đã kiểm toán (Snapshot v2.0 cho các khoản mục 2024 do policy chọn bản công bố tháng 3/2025; một số năm 2023 đã có cho khoản mục flow từ VCI `years`).
  - `restated`/số so sánh đã điều chỉnh: cột 2023 trong báo cáo năm 2024 của VCB/TCB và một số doanh nghiệp; khớp VCI `years` 2023, trong khi Snapshot BS 2023 chỉ có bản `original` từ VCI `quarters`.
- **Kiểm tra PDF:** 5 PDF có SHA-256 khớp `benchmark/phase2/sources.json`. Lưu ý `sources.json` ghi đường dẫn `data/raw_pdfs/phase2/...` cho MWG/TCB nhưng bản local dùng để kiểm tra là bản sao có cùng hash:
  - `HPG_Q4`: `benchmark/phase1/sources/HPG_2024Q4.pdf` (trang 3–6), OCR ảnh render + crop 600 dpi trang 6.
  - `FPT_Q4`: `benchmark/phase1/sources/FPT_2024Q4.pdf` (trang 5–8), OCR.
  - `MWG_Q4`: `benchmark/phase1/sources/MWG_BCTC_Q4_2024.pdf` (trang 5–6), OCR.
  - `VCB_FY`: `benchmark/phase1/sources/VCB_2024.pdf` (trang 66), đọc trực tiếp text layer.
  - `TCB_FY`: `data/raw/pdfs_reconcile/TCB_2024.pdf` (trang 99), OCR.
- Toàn bộ hash đầu vào, hash PDF, ghi chú kiểm chứng từng ô nằm trong JSON. Các trường `human_verified_by` đều để `null`; đây là kết quả kiểm tra của trợ lý, không phải chữ ký xác nhận của người thật.

## 4. Đối chiếu từng ô

### 4.1 Ba ô lỗi chép benchmark (HPG)

Đây là 3 ô nằm trong nhóm 28 ô `version_mismatch` của `source-cells.json`. Sau khi đối chiếu PDF:

| cell_id | Benchmark lưu (VND) | PDF đúng (VND) | Snapshot v2.0 (VND, version, as_of) | Chênh Snap−PDF (VND) | Bằng chứng PDF | Hướng xử lý |
|---|---:|---:|---|---:|---|---|
| `HPG_npat23` | 6.800.388.351.081 | 6.800.388.315.081 | 6.800.388.315.081 (`audited`, `2024-03-25`) | 0 | PDF p.6, Mã 60, cột 'Năm 2023' = 6.800.388.315.081; bản lưu 6.800.388.351.081 đảo chữ số 315/351. Ảnh crop 600 dpi và OCR cùng khớp chuỗi đúng. | Đề xuất đính chính benchmark kèm PDF (người thật xác nhận); không đổi Snapshot. |
| `HPG_npat_parent24` | 12.010.960.895.869 | 12.019.599.565.869 | 12.021.443.836.074 (`audited`, `2025-03-27`) | +1.844.270.205 | PDF p.6, Mã 61, cột 'Năm 2024' = 12.019.599.565.869; bản lưu 12.010.960.895.869. Đã đọc lại ảnh crop red-channel 600 dpi để kiểm tra vùng bị dấu đỏ che. | Đề xuất đính chính benchmark; sau đó vẫn khác phiên bản 2024; không đổi Snapshot. |
| `HPG_npat_parent23` | 6.835.604.334.356 | 6.835.064.334.356 | 6.835.064.334.356 (`audited`, `2024-03-25`) | 0 | PDF p.6, Mã 61, cột 'Năm 2023' = 6.835.064.334.356; bản lưu 6.835.604.334.356 đảo chữ số 064/604. OCR và ảnh crop 600 dpi cùng khớp chuỗi đúng. | Đề xuất đính chính benchmark kèm PDF (người thật xác nhận); không đổi Snapshot. |

- Hai ô `HPG_npat23`, `HPG_npat_parent23`: sau đính chính benchmark sẽ khớp Snapshot FY2023 (cùng khớp VCI `years` 2023). Nguyên nhân là lỗi chép benchmark; không phải Snapshot sai.
- Ô `HPG_npat_parent24`: đính chính benchmark vẫn còn `version_mismatch` vì PDF là bản quý 4/2024 chưa kiểm toán, còn Snapshot v2.0 là bản kiểm toán năm 2024.
- **Chưa tự sửa** `source-cells.json`, Gold/Test riêng tư hay bất kỳ artifact khóa nào; việc đính chính cần người thật xác nhận.

### 4.2 15 ô khác phiên bản năm 2024 (audited vs unaudited) — ngoài 3 ô HPG ở mục 4.1

Các ô này benchmark cố định lấy từ BCTC quý 4/2024 chưa kiểm toán; Snapshot v2.0 theo policy chọn bản kiểm toán năm 2024 (`audited`, as_of tháng 3/2025). Không phải lỗi chép.

| cell_id | Kỳ | Benchmark PDF (VND, trang) | Snapshot v2.0 (VND, version, as_of) | Chênh Snap−PDF (VND) | Nguyên nhân | Hướng xử lý |
|---|---|---:|---|---:|---|---|
| `HPG_assets24` | 2024-12-31 | 224.489.704.917.009 (p.3) | 224.489.707.553.981 (`audited`, `2025-03-27`) | +2.636.972 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `HPG_liabilities24` | 2024-12-31 | 109.842.249.570.293 (p.4) | 109.842.249.570.282 (`audited`, `2025-03-27`) | -11 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `HPG_equity24` | 2024-12-31 | 114.647.455.346.716 (p.5) | 114.647.457.983.699 (`audited`, `2025-03-27`) | +2.636.983 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `HPG_nci_equity24` | 2024-12-31 | 292.832.827.678 (p.5) | 290.990.632.368 (`audited`, `2025-03-27`) | -1.842.195.310 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `HPG_npat24` | FY2024 | 12.020.020.984.285 (p.6) | 12.020.023.621.271 (`audited`, `2025-03-27`) | +2.636.986 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_assets24` | 2024-12-31 | 72.013.238.235.529 (p.5) | 71.999.995.678.620 (`audited`, `2025-03-15`) | -13.242.556.909 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_liabilities24` | 2024-12-31 | 36.216.611.816.559 (p.6) | 36.272.455.573.820 (`audited`, `2025-03-15`) | +55.843.757.261 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_equity24` | 2024-12-31 | 35.796.626.418.970 (p.7) | 35.727.540.104.800 (`audited`, `2025-03-15`) | -69.086.314.170 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_nci_equity24` | 2024-12-31 | 5.933.691.775.223 (p.7) | 5.933.309.621.004 (`audited`, `2025-03-15`) | -382.154.219 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_revenue24` | FY2024 | 62.848.794.351.368 (p.8) | 62.848.794.351.367 (`audited`, `2025-03-15`) | -1 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_gross_profit24` | FY2024 | 23.799.752.019.317 (p.8) | 23.698.348.369.916 (`audited`, `2025-03-15`) | -101.403.649.401 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_npat24` | FY2024 | 9.420.078.521.864 (p.8) | 9.427.422.530.444 (`audited`, `2025-03-15`) | +7.344.008.580 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `FPT_npat_parent24` | FY2024 | 7.849.035.065.588 (p.8) | 7.856.767.812.178 (`audited`, `2025-03-15`) | +7.732.746.590 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `MWG_assets24` | 2024-12-31 | 70.218.709.730.062 (p.5) | 70.437.775.721.604 (`audited`, `2025-03-25`) | +219.065.991.542 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |
| `MWG_liabilities24` | 2024-12-31 | 42.097.132.906.207 (p.6) | 42.316.198.897.749 (`audited`, `2025-03-25`) | +219.065.991.542 | Khác phiên bản 2024: audited (Snapshot) vs unaudited (PDF) | Giữ benchmark PDF + giữ fact Snapshot; không cần v3 cho ô này. |

> `FPT_revenue24` chỉ chênh 1 VND giữa bản PDF chưa kiểm toán và bản VCI `years` 2024 đã kiểm toán; đây vẫn là khác phiên bản theo đúng policy, không phải lỗi chép. (Nếu cộng thêm `HPG_npat_parent24` ở mục 4.1, tổng số ô khác phiên bản 2024 sau đính chính benchmark là 16.)

### 4.3 10 ô khác phiên bản năm 2023 (original vs audited/restated) — BS

Tất cả là khoản mục BS (`stock`). Giá trị benchmark khớp số so sánh 2023 đã kiểm toán/restated trong PDF và khớp VCI `years` 2023; Snapshot v2.0 chỉ có 2023Q4 gốc (`original`) từ VCI `quarters`. Nguyên nhân ETL: `normalize_ticker_vci_records` chỉ nạp BS ở vòng quý (`include_bs=True`), bỏ BS khi nạp `years` (`include_bs=False`, `vn30_etl.py` dòng 426-451).

| cell_id | Kỳ | Benchmark PDF (VND, trang) | Snapshot v2.0 (VND, version, as_of) | Chênh Snap−PDF (VND) | Nguyên nhân | Hướng xử lý |
|---|---|---:|---|---:|---|---|
| `HPG_nci_equity23` | 2023-12-31 | 65.769.846.491 (p.5) | 65.769.846.489 (`original`, `2024-01-30`) | -2 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `FPT_assets23` | 2023-12-31 | 60.282.827.532.899 (p.5) | 60.325.276.051.932 (`original`, `2024-01-25`) | +42.448.519.033 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `FPT_liabilities23` | 2023-12-31 | 30.349.816.316.666 (p.6) | 30.376.921.097.518 (`original`, `2024-01-25`) | +27.104.780.852 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `FPT_equity23` | 2023-12-31 | 29.933.011.216.233 (p.7) | 29.948.354.954.414 (`original`, `2024-01-25`) | +15.343.738.181 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `FPT_nci_equity23` | 2023-12-31 | 4.958.854.855.687 (p.7) | 4.958.194.500.693 (`original`, `2024-01-25`) | -660.354.994 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `MWG_assets23` | 2023-12-31 | 60.111.237.212.724 (p.5) | 60.107.878.446.295 (`original`, `2024-01-30`) | -3.358.766.429 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `MWG_liabilities23` | 2023-12-31 | 36.751.679.245.386 (p.6) | 36.748.320.478.957 (`original`, `2024-01-30`) | -3.358.766.429 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `VCB_assets23` | 2023-12-31 | 1.839.724.560.000.000 (p.66) | 1.839.223.339.000.000 (`original`, `2024-01-30`) | -501.221.000.000 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `VCB_equity23` | 2023-12-31 | 165.080.490.000.000 (p.66) | 168.543.324.000.000 (`original`, `2024-01-30`) | +3.462.834.000.000 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |
| `TCB_equity23` | 2023-12-31 | 131.616.065.000.000 (p.99) | 131.628.065.000.000 (`original`, `2024-01-22`) | +12.000.000.000 | Khác phiên bản 2023: original Q4/2023 (Snapshot) vs audited/restated (PDF; khớp VCI years 2023) | Giữ benchmark PDF + giữ fact Snapshot; giới hạn phủ BS năm/restated; cân nhắc v3 nếu duyệt. |

> Ghi chú: một số bản VCI `years` 2023 có `updateDate` sau `publicDate` (ví dụ VCB `updateDate` 2025-11-04; TCB 2025-03-18). Nếu dùng `years` để bổ sung số restated vào Snapshot mới, cần xử lý `as_of_date` và nguồn công bố cẩn thận, không chỉ copy `publicDate`.

### 4.4 Bốn ô thiếu — `total_liabilities` ngân hàng (VCB, TCB)

Cả 4 ô benchmark đều khớp PDF nguồn (VCB text layer p.66; TCB OCR p.99). VCI raw có `bsa54`; Snapshot v2.0 không có dòng `total_liabilities` nào cho nhóm `bank`.

| cell_id | Benchmark PDF (VND, trang) | VCI quarters Q4 (VND, publicDate) | VCI years (VND, publicDate; updateDate) | Hướng xử lý |
|---|---:|---|---|---|
| `VCB_liabilities24` | 1.889.664.354.000.000 (p.66) | 1.889.664.354.000.000 (2025-03-29) | 1.889.664.354.000.000 (2025-03-29; 2025-03-31) | Không tự điền; giữ benchmark/trạng thái thiếu; bổ sung catalog/ETL ngân hàng trong v3 nếu duyệt. |
| `VCB_liabilities23` | 1.674.644.070.000.000 (p.66) | 1.670.680.015.000.000 (2024-01-30) | 1.674.644.070.000.000 (2024-03-29; 2025-11-04) | Không tự điền; giữ benchmark/trạng thái thiếu; bổ sung catalog/ETL ngân hàng trong v3 nếu duyệt. |
| `TCB_liabilities24` | 830.858.928.000.000 (p.99) | 830.858.928.000.000 (2025-03-17) | 830.858.928.000.000 (2025-03-18; 2025-03-18) | Không tự điền; giữ benchmark/trạng thái thiếu; bổ sung catalog/ETL ngân hàng trong v3 nếu duyệt. |
| `TCB_liabilities23` | 717.865.947.000.000 (p.99) | 717.853.947.000.000 (2024-01-22) | 717.865.947.000.000 (2024-03-28; 2025-03-18) | Không tự điền; giữ benchmark/trạng thái thiếu; bổ sung catalog/ETL ngân hàng trong v3 nếu duyệt. |

**Nguyên nhân kỹ thuật:**

1. `BANK_SPECS` trong `src/fin_assistant/etl/vn30_etl.py` (dòng 136-155) thiếu mapping `VciFieldSpec("total_liabilities", "BS", "stock", "bsa54")`.
2. `PILOT_ITEM_CATALOG`/`CANONICAL_ITEM_CATALOG` trong `src/fin_assistant/etl/schema.py` chỉ định nghĩa `total_liabilities` cho `non_financial`, không có `PilotItemSpec` cho `bank`. Nếu chỉ thêm mapping vào `BANK_SPECS`, ETL sẽ lỗi `KeyError` tại `CANONICAL_ITEM_CATALOG[(entity_group, spec.item_code)]` (dòng 354).
3. Semantic catalog `src/fin_assistant/semantic/catalog.py` đặt `BS.TOTAL_LIABILITIES` và metric `total_liabilities`/`liabilities_to_equity` trong `NF_ONLY`; cần quyết định mở scope ngân hàng nếu muốn truy vấn chỉ tiêu này cho bank.
4. Nếu chỉ map `bsa54` từ `quarters`: 2 ô 2024 (VCB/TCB) sẽ khớp benchmark, nhưng 2 ô 2023 sẽ lấy bản 2023Q4 gốc (VCB 1.670.680.015.000.000; TCB 717.853.947.000.000), khác số restated của benchmark. Muốn khớp cả 4 ô còn cần chính sách nạp BS năm/restated từ VCI `years` vào kỳ Q4 hoặc cập nhật cách `check_snapshot.py` chọn quan sát BS (`stock` hiện chỉ đọc dòng `Q` quý 4).

## 5. Quyết định về Snapshot v3

**Đợt đối chiếu này không dựng lại Snapshot v3.** Lý do:

- Không có giá trị hiện có nào của v2.0 bị chứng minh là ghi sai so với nguồn VCI và phiên bản đã ghi.
- 3 ô HPG là lỗi chép benchmark, không phải lỗi Snapshot.
- 26 ô lệch còn lại là khác biệt phiên bản báo cáo theo đúng policy v2.0.
- 4 ô thiếu là lỗ hổng phạm vi catalog/ETL ngân hàng. Việc bổ sung chúng làm thay đổi số dòng/hash Snapshot, schema và phạm vi semantic (và có thể cả policy phiên bản BS), nên cần người thật xác nhận trước. Ngoài ra, `scripts/build_phase4_snapshot.py` hiện dựng v3 chỉ từ CSV v1.0 (đã thiếu 4 fact ngân hàng), nên muốn có 4 fact này phải **chạy lại ETL từ VCI cache** với schema/BANK_SPECS đã mở rộng, rồi validate và lập manifest mới — không thể chỉ lọc lại v1.0.
- **Tình trạng workspace tại lần kiểm tra này:** đã có `data/snapshots/v3.0/`, `data/reference/snapshot_v3.0_manifest.json` và các thay đổi code ETL/schema/semantic chưa commit. Hash các artifact v3 hiện có khớp manifest; test `tests/etl` và `tests/semantic/test_v1_metrics.py` đạt. Đây là ứng viên đã tồn tại trước khi đợt đối chiếu hoàn tất, không phải Snapshot được dựng lại trong đợt này; chưa có bằng chứng người thật duyệt policy/phát hành. JSON ghi nhận riêng trạng thái và hash để tránh nhầm “không dựng trong đợt này” thành “không tồn tại trong workspace”. Không tự ghi đè hay xóa các artifact đó.

**Đề xuất phạm vi nếu người thật duyệt dựng phiên bản mới:**

- **Phương án A (tối thiểu, chỉ total_liabilities ngân hàng):** mở catalog/schema cho `bank` + `total_liabilities`; thêm mapping `bsa54`; mở scope semantic theo quyết định; chạy lại ETL từ VCI cache để tạo Snapshot phiên bản mới (không sửa v1.0/v2.0); cập nhật test, manifest, tài liệu và gói bàn giao; kiểm hash. Phương án này chỉ đưa 2 ô 2024 khớp benchmark; 2 ô 2023 vẫn là bản gốc.
- **Phương án B (mở rộng BS năm/restated):** ngoài A, nạp BS từ VCI `years`, định nghĩa rõ phiên bản/ngày `as_of` cho số restated (lưu ý `updateDate` sau `publicDate` ở VCI), cập nhật quy tắc chọn quan sát BS quý 4 trong checker/query. Cần quyết định chính sách trước khi làm.
- Trong cả hai phương án: không sửa benchmark khóa, Gold/Test riêng tư, Snapshot v1.0/v2.0 hay ZIP bàn giao đã đóng; người thật xác nhận phạm vi và kết quả trước khi phát hành.

## 6. Tái lập và kiểm tra

Từ thư mục gốc repo:

```powershell
python -X utf8 benchmark/phase2/check_snapshot.py --facts data/snapshots/v2.0/fact_financials_vn30_v2.0.csv
```

- Lệnh trên tái lập trạng thái trước khi xét đính chính benchmark: 48 khớp / 28 `version_mismatch` / 4 `no_direct_observation`.
- Kiểm tra PDF/OCR và phân loại sau khi đọc PDF được lưu trong JSON này; hiện không có script OCR/reconciliation tương ứng trong workspace để tái lập tự động. Hash 5 PDF được ghi trong JSON và khớp các tệp local đã kiểm tra.
- `source-cells.json` chưa được sửa; 3 lỗi chép HPG vẫn chờ người thật xác nhận trước khi đính chính benchmark.
- Không commit PDF, VCI cache, CSV Snapshot hay ZIP (đều thuộc vùng Git-ignore); chỉ các tệp công khai dạng văn bản/JSON/script mới được thêm vào repo.

## 7. Phân định trợ lý và người thật

- **Trợ lý đã làm:** đọc/OCR PDF nguồn, đối chiếu 32 ô, phát hiện 3 lỗi chép HPG, xác định nguyên nhân 4 ô thiếu, phân loại 26 ô lệch phiên bản, lập JSON và tài liệu này.
- **Chưa có xác nhận của người thật:** không có chữ ký/xác nhận nào được ghi thay. Cần người thật (Hiền/TV4/Chi hoặc người được phân công) xác nhận 3 đề xuất đính chính benchmark HPG và quyết định có duyệt phạm vi Snapshot v3 hay không; Linh vẫn rà soát độc lập gói Snapshot v2.0 theo kênh riêng.
