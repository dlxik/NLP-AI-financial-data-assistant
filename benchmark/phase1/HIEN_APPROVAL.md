# Xác nhận của Hiền — cập nhật 30/11/2026 (đổi bộ 5 mã)

Hiền đã duyệt kết quả kiểm chứng do trợ lý thực hiện cho 30 câu pilot ngày 28/11/2026.
Ngày 30/11/2026, theo chỉ đạo của nhóm, bộ mã pilot được đổi từ
`FPT, HPG, VNM, VCB, CTG` sang **`FPT, HPG, MWG, VCB, TCB`**. 30 câu, 27 ô nguồn,
Gold và file PDF manifest đã được sinh lại từ `build.mjs`/`audit.mjs` bằng số liệu thật
lấy từ BCTC của MWG và TCB; thuật toán kiểm chứng và cấu trúc câu hỏi không đổi.

- Duyệt ở dạng **chấp nhận kết quả kiểm chứng của trợ lý**, không phải Hiền tự đọc PDF
  hay tự tính tay. Vì vậy `hien_checked_source` và `hien_recalculated` vẫn là `false`.
- `hien_approved_assistant_verification` vẫn ghi nhận quyết định duyệt riêng cho từng câu;
  bản cập nhật 30/11 thay hash các artifact để phản ánh đúng nội dung đã đổi.
- Ca P28 vẫn là ca **che chủ động ô VCSH đầu kỳ**, không phải doanh nghiệp thiếu BCTC.
- Chưa có xác nhận TV5, chưa chạy tấn công bộ chấm, chưa nghiệm thu cổng Giai đoạn 1.

Hash dùng SHA-256 trên `JSON.stringify(JSON.parse(nội dung))` để không bị ảnh hưởng bởi
LF/CRLF khi Git checkout.

| Artifact | SHA-256 (bản 30/11/2026) |
|---|---|
| `source_cells.json` | `ae2faf1083601cbf71b6fea01fc2ef74a0e62e9ef6d3b51fdbd5330649909032` |
| `pilot_questions.json` | `29be7c09344556206e70c3cc0146da578e9a1c7636fe45988f49eb53f12b3c31` |
| `pilot_gold.json` | `4a75685122ae4e8a26245f0ff1fc2cd9ceb1b27390fab7e8f763580ebafa459b` |
| `contrast_pairs.json` | `400c53d8c35354ff3ffdd20eb060223307012f213dfbc7f82abb2f1dde689764` |
| `input_fixtures.json` | `a36c18307ee829331cedf1a59be8e368af0b14c1027e4a464f7528201e9c5af4` |
| `sources/manifest.json` | `fa64ad200a2154187f093df2100b42df0fd6b597450ae132eb339b989afaccce` |

Lệnh kiểm tra:

```powershell
node benchmark/phase1/validate.mjs --gate
```

Lệnh trên sẽ báo `Hiền approved assistant verification: 30/30` nhưng vẫn
`GATE NOT APPROVED` vì 30 mục tự đọc/tự tính của Hiền và mẫu TV5 chưa hoàn tất — đây là
trạng thái đúng, không được tự sửa cờ để "đạt" cổng.
