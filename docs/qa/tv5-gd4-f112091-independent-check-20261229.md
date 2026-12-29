# TV5 · Kiểm độc lập bốn lượt `f112091` và B0 bộ B/C (29/12/2026)

Ngày 29/12/2026. Chấm lại từ các gói log Dev công bố trong `artifacts/phase4/`; **không mở 36 câu Test niêm phong**. Toàn bộ tệp giải nén, Gold điều kiện và quyết định từng câu lưu nội bộ trong `runs/tv5-audit/f112091-20261229/` (không commit lên Git).

## 1. Xác minh SHA-256 gói bàn giao

Cả năm gói ZIP đều khớp chính xác tệp `.sha256` đi kèm:

| Gói ZIP | SHA-256 thực tế | Khớp sidecar |
|---|---|---|
| `dev27-original-01-f112091-lanh.zip` | `078141e3c7db4553a6abc34eba67db414832ab31bb4927d2cf70c118d654c8c6` | Khớp |
| `dev27-original-02-f112091-lanh.zip` | `20f4b3ac310775cf13a783e43ad230ad76a1bdaba66fbce83d82bc86ea6fb454` | Khớp |
| `dev27-paraphrase-d-f112091-lanh.zip` | `c1da9bd486969d35b79d5362de1ea4f76bc8d10f9a9330ee225cf8171ddc294a` | Khớp |
| `dev38-pdf-candidate-f112091-lanh.zip` | `e3f83b5324954e2a7d1edf671489c76edc02a6c647b3fff93bffb7cb6993b5e5` | Khớp |
| `tv4-b0-dev27-b-c-20261228.zip` | `4235d8512873f6c304732d54f0d6bb43b5f39f598121994a5bbb2af32d789088` | Khớp |

## 2. Kết quả chấm độc lập (`scripts/score_phase4.py`)

Tất cả các lượt Dev-27 dùng Gold `dev27-original.zip` có `accepted_periods` đã duyệt (`D414=['FY2025']`, `D427=['FY2023']`; SHA-256 `15d7f43541b4d4ee9ec28aa9d14f72ac5eba12b3279780d5fac8dd6cda0c18f5`).

| Tập & Phương pháp | Chế độ | Đúng hành vi | Đúng số (`ok`) | Sai âm thầm | `first_pass` suy ra | SHA-256 `decisions.jsonl` | Trùng byte bản kèm ZIP |
|---|---|---:|---:|---:|---|---|---|
| Dev-27 gốc lượt 1 (`f112091`, C2.2) | `repair` (s11) | **21/27** | **17/23** | **0/27** | 13/27 (10/23 số, 0 sw) | `40a1cef8fd94…` | Có |
| Dev-27 gốc lượt 2 (`f112091`, C2.2) | `repair` (s11) | **21/27** | **17/23** | **0/27** | 13/27 (10/23 số, 0 sw) | `40a1cef8fd94…` | Có |
| Bộ D (`f112091`, C2.2) | `repair` (s11) | **19/27** | **15/23** | **2/27** | 16/27 (13/23 số, 1 sw) | `fce021c899f8…` | Có |
| Dev-38 `pdf-candidate` (`f112091`, C2.2, **Gold lịch sử** `368efc83…`) | `repair` (s11) | **33/38** | **33/38** | **5/38** | 24/38 (24/38 số, 5 sw) | `4fa7a2cf5ff0…` | Có |
| Dev-38 `pdf-candidate` (`f112091`, C2.2, **chính sách kỳ ROE 5 ID** `7c04f341…`) | `repair` (s11) | **38/38** | **38/38** | **0/38** | 29/38 (29/38 số, 0 sw) | `b74d782cb5aa…` | — |
| Bộ B (B0 trên `main`) | `first_pass` | **2/27** | **1/23** | **8/27** | — | `b94b631d4d47…` | Có |
| Bộ C (B0 trên `main`) | `first_pass` | **1/27** | **1/23** | **8/27** | — | `f29be5de8d0f…` | Có |

- Hai lượt Dev-27 gốc tại `f112091` trùng nhau từng byte (`40a1cef8fd94…`), độ dao động = `0`.
- Trên Dev-38 `pdf-candidate`, `f112091` không có lỗi thực thi (`0/38`); năm ca lệch theo Gold lịch sử là đúng 5 ID ROE đã được TV5 duyệt chính sách kỳ `["TTM@2024-12-31", "FY2024"]` (`D2R01, D2R03, D2R05, D2R07, D2R09`), nên theo chính sách kỳ ROE đạt **38/38, 0 sai âm thầm**.
- Lưu ý: đối chứng B0 trên bộ B/C ở bảng trên là B0 bản `main` (`tv4-b0-dev27-b-c-20261228.zip`); nếu phiên mù dùng gói đóng băng `b0-1.2.zip` (`1c20a9fa…`), bảng đối chứng chính dùng số của gói đóng băng (1/27 bộ B, 1/27 bộ C, 3/27 bộ D theo phiếu TV2/TV5).

## 3. Kết luận cổng Dev tại `f112091`

- **Dev-27 gốc (2 lượt cùng môi trường):** đều đạt **21/27** (`≥ 19/27`), **0/27** sai âm thầm (`≤ 2/27`), vượt xa C2.1 (`11/27`, `7/23` đúng số, `13/27` sai âm thầm) và B0 (`2/27`, `2/23` đúng số, `9/27` sai âm thầm).
- **Bộ D (27 câu diễn đạt mới chưa lộ):** đạt **19/27** (`15/23` đúng số, `2/27` sai âm thầm), giảm đúng **2 câu** so với Dev-27 gốc — đạt ngưỡng không giảm rõ (`≤ 2` câu) của [kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev).
- **Dev-38 hồi quy:** **33/38** theo Gold lịch sử (**38/38, 0 sai âm thầm** theo chính sách kỳ ROE 5 ID), không hồi quy so với C2.1 (`12/38`) và tốt hơn `39f264d` (`32/38`).
- **Đủ điều kiện cổng Dev để cả 5 thành viên ký quyết định và tiến hành lập `lock.approved.json` cho phiên mù 36 câu** (trên bản clone `core.autocrlf=false` kèm `--b0-zip artifacts/tv2/b0-1.2.zip`).
