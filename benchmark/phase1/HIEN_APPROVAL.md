# Hồ sơ duyệt Gold pilot của Hiền

## Kiểm lại ngày 03/12/2026 sau khi sửa nguồn HPG và MWG

Hiền đã ủy quyền cho trợ lý kiểm chứng và ghi nhận việc duyệt. Codex đã thực hiện lần kiểm này. Cả 30 mục trong `review_register.json` ghi nhận hình thức duyệt đó và sáu hash hiện hành. Các ô ghi Hiền tự đọc PDF, tự tính và Linh đối chiếu độc lập vẫn để trống hoặc `false`.

- **HPG.** Trang PDF 6, mã số 10, doanh thu cả năm 2024 là **138.855.112.131.387 VND**. P07 dùng trực tiếp ô này, P10 dùng làm tử số tăng trưởng, P20 dùng làm một cách hiểu, P30 lấy cả năm trừ quý IV.
- **MWG.** Báo cáo năm trước đây được dẫn ở P03 chỉ có cột năm trên trang doanh thu. Đã thay nguồn của cả 7 ô bằng cùng BCTC hợp nhất quý IV/2024. Trang 7 có các cột quý và cả năm, trang 8 có LNST, trang 6 có VCSH đầu năm **23.359.557.967.338 VND**. P15 sau khi tính lại là **14,5035%**. P28 vẫn chủ động che chính ô này.
- **Mẫu trợ lý đối chiếu thêm.** Xếp 30 ID tăng dần theo SHA-256 của chuỗi UTF-8 `TV5-20261203-v1/<ID>` rồi lấy 3 ID đầu. P23 khớp phép trừ hai cột quý IV ở trang 6 HPG, `34.490.282.626.689 − 34.383.804.927.755 = 106.477.698.934 VND`. P20 cần hỏi riêng quý IV hay cả năm. P21 ở trang 8 FPT có chênh lệch `2.917.405.102.569 VND` hoặc tăng `19,85924536%`, nên cần hỏi đơn vị đo. Mẫu do Linh đối chiếu được ghi riêng trong [phiếu TV5](TV5_SAMPLE.md).
- **Tính lại Gold.** `audit.mjs` dùng phân số BigInt tách khỏi code TV2. Khớp 27 ô với bản chép đã hiệu chỉnh, 30 hành động, 26 kết quả số và hash của 5 PDF. `validate.mjs --require-pdfs` kiểm thêm các dòng so sánh và cả 6 cặp. [Kết quả từng câu và từng ô](assistant_audit.json).

Hash Gold hiện hành theo `sha256_json_stringify` là `a6f32800652705650bb484fe3e8f0901ac6a36e85e19c1c8ca281803caedbaca`. Lệnh `node benchmark/phase1/validate.mjs --gate --require-pdfs` xác nhận 30/30 mục duyệt khớp hiện vật. Cổng tiếp tục chờ phần kiểm cá nhân theo kế hoạch.

## Lịch sử ngày 30/11/2026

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
