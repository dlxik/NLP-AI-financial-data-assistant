# Giai đoạn 1 của Hiền — TV4

**Cập nhật 03/12/2026:** Linh đã xác nhận [phiếu TV5](TV5_SAMPLE.md) 5/5; nhóm chấp thuận cổng GĐ1 theo [biên bản trong HANDOFF](HANDOFF.md). Phần kỹ thuật trong checkout đạt kiểm tra; Hiền đã tự kiểm 30/30 theo hồ sơ v0.3. Các đoạn bên dưới ghi lịch sử phiên bản trước, không thay trạng thái mới nhất.

**Lịch sử 28/11:** [Hiền đã duyệt kết quả kiểm chứng qua trợ lý](HIEN_APPROVAL.md) cho 30 câu. Tại thời điểm đó, phần kiểm tra tự tay của Hiền và kiểm tra độc lập TV5 không được ghi nhận thay bằng việc duyệt này.

Ngày chuẩn bị: 22–23/11/2026. Vai trò và 5 mã đã được Hiền xác nhận trong phiên làm việc.

**Lịch sử lúc chuẩn bị 22–23/11:** bộ hồ sơ pilot khi đó chưa được con người nghiệm thu. Trợ lý chép ô số từ ảnh báo cáo và tính số học trong chương trình riêng; không dùng code TV2. Trạng thái nghiệm thu mới nhất nằm ở đầu tài liệu và trong `HANDOFF.md`.

## Mở theo thứ tự

**Tích hợp 29/11/2026:** [Bản xuất Gold cho TV5](evaluation/README.md) có 30 câu theo schema chấm dự thảo. **Cập nhật 30/11/2026:** bộ mã đã đổi sang `FPT, HPG, MWG, VCB, TCB` theo chỉ đạo của nhóm; 30 câu, 27 ô và Gold được sinh lại, ROE vẫn là `roe_total` (tổng LNST/tổng VCSH). TV1 đã đối chiếu hash 5 PDF nguồn và bàn giao [snapshot 27 ô](../../docs/data/tv1_pilot_handoff.md). Duyệt ngày 28/11 đã được thay bằng bản duyệt mới trong `HIEN_APPROVAL.md`; các mục tự đọc/tự tính của Hiền và mẫu TV5 vẫn chưa xong.

**Mới:** [Kết quả kiểm chứng ngày 23/11/2026](VERIFICATION.md) — đã đọc lại ô nguồn và tính lại bằng số học chính xác, không phát hiện lỗi số.

1. [Bộ 30 câu và lời giải](PILOT_VA_GOLD.md): bản dễ đọc để Hiền kiểm tra.
2. [Đối chiếu công trình](RELATED_WORK.md) và [30 mẫu có nhãn](related_work_samples.json).
3. [Khung họ câu cho 120 câu giai đoạn 2](QUESTION_FAMILIES.md).
4. [Quy ước Gold và schema](ANNOTATION_GUIDE.md).
5. [Việc còn lại và bàn giao](HANDOFF.md).

## Các tệp máy đọc

| Tệp | Nội dung |
|---|---|
| `pilot_questions.json` | 30 câu, họ câu, mã, kỳ, fixture; công khai pilot |
| `pilot_gold.json` | Hành động, kết quả, công thức, toán hạng, cảnh báo cụ thể |
| `source_cells.json` | 27 ô chép trực tiếp, trang PDF/trang in, hàng, cột, đơn vị |
| `sources/manifest.json` | 5 báo cáo thực dùng, URL, SHA256, phiên bản |
| `contrast_pairs.json` | 6 cặp đối lập, không tách hai vế qua Dev/Test |
| `input_fixtures.json` | Allowlist đầu vào thường và ca che vốn đầu kỳ |
| `review_register.json` | Sổ kiểm 30 câu của Hiền và 5 câu TV5 đã ghi nhận |

5 mã: FPT (công nghệ), HPG (thép), MWG (bán lẻ), VCB và TCB (ngân hàng). Chưa xác nhận tư cách VN30 tại ngày danh mục do TV1 chốt. Bộ này dùng BCTC 2024 để kiểm tra phương pháp; **không phải kho dữ liệu 5 năm**, cũng không phải số liệu kỳ gần nhất năm 2026.

Snapshot bằng chứng v0.1 cố định bản quý IV của HPG/FPT/TCB, bản năm kiểm toán của MWG và VCB (VCB trình bày lại số 2023). Không tự cập nhật sang phiên bản mới hơn. Cả 5 dùng báo cáo hợp nhất theo VAS. Số doanh thu quý của MWG được đối chiếu chéo qua API tài chính CafeF (tổng 4 quý bằng đúng doanh thu năm trên BCTC kiểm toán); số của TCB được đọc từ BCTC quý IV dạng scan bằng OCR. Các bản tải để đối chiếu không thuộc snapshot tính Gold.

## Kiểm tra

Yêu cầu Node.js 18+; không cần cài thư viện để chạy kiểm tra:

```powershell
node benchmark/phase1/validate.mjs --require-pdfs
node benchmark/phase1/validate.mjs --gate
```

Lệnh đầu kiểm tra cấu trúc, công thức, tham chiếu, thứ hạng, cặp đối lập và hash PDF. Lệnh `--gate` kiểm cả bản ghi TV4/TV5; hiện trả mã thoát 0 trên hồ sơ đã duyệt. Lệnh này không tự xác minh hành động rà nguồn của con người hoặc thay bộ test bộ chấm; quyết định nhóm được ghi riêng trong `HANDOFF.md`.

`node benchmark/phase1/build.mjs` tái sinh dữ liệu và bản đọc từ các ô số chép trong script. Lệnh này ghi đè bộ câu/Gold; chỉ chạy khi cập nhật nháp, không chạy trên bản đã nghiệm thu. Phiếu review hiện có được giữ nguyên, nhưng cần hủy hiệu lực review liên quan nếu thay câu/số. Giữ PDF đã tải để manifest tái sinh có hash.

PDF và ảnh kiểm tra được giữ cục bộ ở `sources/`, loại khỏi Git. URL và hash nằm trong manifest để TV5 tải đúng bản. Kiểm tra quyền chia sẻ trước khi đưa toàn văn lên kho chung; đây không phải tuyên bố giấy phép phân phối lại. Không tạo hoặc công khai Test chính trong giai đoạn này.
