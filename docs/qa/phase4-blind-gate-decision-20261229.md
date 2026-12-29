# Biên bản chốt cổng Dev và phê duyệt mở phiên mù GĐ4 (29/12/2026)

Ngày lập: 29/12/2026 · Phạm vi: Khóa toàn bộ điều kiện chạy phiên mù 36 câu giữ riêng (252 lượt thực: 36 B0 đóng băng + 108 C2.1 + 108 C2.2 ở chế độ `repair`, 3 seed `11, 22, 33`; suy ra 216 dòng `first_pass`, tổng 468 dòng chấm).

## 1. Căn cứ đạt cổng Dev tại commit `f112091`

Theo [phiếu kiểm độc lập TV5 ngày 29/12](tv5-gd4-f112091-independent-check-20261229.md) (SHA-256 5/5 gói khớp, `decisions.jsonl` trùng byte 100%):

- **Dev-27 gốc (2 lượt cùng môi trường):** đều đạt **21/27** đúng hành vi (`≥ 19/27`), **17/23** đúng số, **0/27** sai âm thầm (`≤ 2/27`), dao động = `0`; vượt xa C2.1 (`11/27`, `7/23` đúng số, `13/27` sai âm thầm) và B0 (`2/27`, `2/23` đúng số, `9/27` sai âm thầm).
- **Bộ D (27 câu diễn đạt mới chưa lộ):** đạt **19/27** đúng hành vi, **15/23** đúng số, **2/27** sai âm thầm — giảm đúng **2 câu**, đạt ngưỡng không giảm rõ (`≤ 2` câu) của [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev).
- **Dev-38 `pdf-candidate`:** đạt **33/38** theo Gold lịch sử (`0` lỗi thực thi) và **38/38, 0 sai âm thầm** theo chính sách kỳ ROE 5 ID đã duyệt (`D2R01, D2R03, D2R05, D2R07, D2R09`).

## 2. Cấu hình, dữ liệu và mã băm khóa phiên mù

| Thành phần | Giá trị / SHA-256 |
|---|---|
| Commit mã chạy (`core.autocrlf=false`) | `f112091d943de55268f44199f4c012e55cff4ae4` |
| Snapshot v2.0 (`fact_financials_vn30_v2.0.csv`) | `9e299c28f7fccb73a552b8885887cb146b240e29cff721d0b3b6b34dfcc1765e` (9.578 dòng; không sửa Snapshot/Gold) |
| Gói B0 đóng băng (`artifacts/tv2/b0-1.2.zip`) | `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd` |
| Câu hỏi phiên mù (`questions.for-runner.json`, v1.1, 36 câu) | `de63e8e5b72607fd6f9d8cefcb128600e6c145f8893abbc79d79468c3b39b3f2` |
| Gold 36 câu đã đối chiếu TV4–TV5 | `c9079b54e88423126523f18af3a467073a2fe15a8e0a86109ef885dc85a8047a` |
| Manifest 7 tệp scorer (toàn LF) | `d09cf986088470ea208c5e5d8b987704971f8af851392af594f3d0ee737b2ad4` |
| Model & cấu hình LLM | `qwen2.5:7b` Q4_K_M (`digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`), `temperature=0`, `seed=[11,22,33]`, `context=8192`, `timeout=600s`, `max_retries=0`, `max_repair_calls=2` |
| Máy & môi trường thực thi phiên mù | Máy TV4 (Hiền, giữ nguyên tính bảo mật Test Keeper): Ollama `0.40.26`, runner `llamacpp`, CPU (`size_vram=0`), `context_length=8192` |

## 3. Xác nhận nguồn dữ liệu & ngoại lệ (TV1 — Chi)

- **Snapshot v2.0:** `data/reference/snapshot_v2.0_manifest.json` (`1bf32fe1…`), `fact_financials_vn30_v2.0.csv` (`9e299c28…`), `fact_financials_wide_v2.0.csv` (`99fd77b1…`).
- **Hồ sơ 52 báo cáo nguồn:** 52/52 `source_report_id` verified, 38 PDF unique có hash, 0 `source_unverified` ở mức report.
- **Ngoại lệ nguồn đã chốt (không sửa Snapshot/Gold):**
  - `H416`: 3 ô STB (`2022Q4 nci`, `2023Q4 nci`, `FY2023 net_income_parent`) = `accepted_with_evidence`.
  - `H432`: 2 ô CTG FY2022 (`92133805d28a8e03`, `99d7c77684a919cf`) = `source_unverified (version/source mismatch)`, giữ trong mẫu 36 câu và chấm có điều kiện theo Snapshot/Gold khóa.
  - 6 ô `total_liabilities` ngân hàng thiếu (`HDB 2022/2023`, `VPB 2023/2024`, `MBB 2024/2025`) = giới hạn ETL/catalog.

## 4. Phê duyệt của cả 5 thành viên (29/12/2026)

Cả năm thành viên đã xác nhận đồng ý chốt quy ước chấm GĐ4 ([tv5-gd4-scoring-policy-candidate.md](tv5-gd4-scoring-policy-candidate.md)), dùng gói `b0-1.2.zip` (`1c20a9fa…`), giữ nguyên Snapshot v2.0 và mở phiên mù 36 câu tại `f112091`:

- [x] **TV1 — Chi:** Đã xác nhận Snapshot v2.0, hồ sơ 52 báo cáo và các ngoại lệ nguồn.
- [x] **TV2 — Cúc:** Đã xác nhận `f112091` và gói đóng băng `b0-1.2.zip` (`1c20a9fa…`).
- [x] **TV3 — Lanh:** Đã bàn giao đủ log Dev `f112091` và đồng ý mở phiên mù.
- [x] **TV4 — Hiền:** Đã xác nhận 36 câu v1.1, Gold đối chiếu và vận hành phiên mù trên bản clone `core.autocrlf=false`.
- [x] **TV5 — Linh:** Đã hoàn tất kiểm độc lập `f112091` và đồng ý khóa mở phiên mù.
