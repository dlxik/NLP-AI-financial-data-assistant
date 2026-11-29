# TV4 — chuẩn bị Giai đoạn 2

Ngày 29/11/2026: **chưa hoàn thành Giai đoạn 2**, chưa khóa Test chính.

Hiền chọn FPT, HPG, MWG, VCB, TCB; ROE cổ đông mẹ: tổng LNST cổ đông mẹ 4 quý
chia bình quân vốn cổ đông mẹ đầu/cuối cửa sổ, không fallback số cuối kỳ.
[decisions.json](decisions.json) ghi quyết định của Hiền, không phải nghiệm thu toàn nhóm.
Gold ROE tổng ở Phase 1 vẫn là bản lịch sử, không dùng làm Gold ROE cổ đông mẹ.

## Đã làm

- [20 câu Dev giả lập](../dev/phase2/cases.json), Gold độc lập với code TV2,
  đủ đầu vào, công thức, đơn vị, trạng thái và cảnh báo theo mã/kỳ.
  SYN_* là doanh nghiệp giả, không phải số liệu của 5 mã pilot.
- 6 cặp đối lập: Q3/9M; tăng tương đối/điểm phần trăm; top doanh thu/top tăng trưởng;
  rỗng/thiếu mẫu số; ROE vốn dương/âm; YoY/QoQ. Có nhãn mơ hồ,
  ngân hàng, mẫu số 0, thiếu vốn đầu kỳ, YTD→quý và số dư stock.
- Kiểm tra provenance, cặp, trùng ID, rò rỉ Dev/Test theo family/template/tình huống
  nguồn/pair/câu giống nhau; đối chiếu cả pilot công khai.
- Khóa SHA256, không ghi đè; yêu cầu review rò rỉ gắn đúng hash.
  Khóa danh sách không đồng nghĩa nghiệm thu Gold.
- 6 test Node, tính lại đáp án số và thử ca lỗi bộ kiểm tra/khóa.

Hai đơn vị pct/percentage_point là cố ý theo câu hỏi so sánh số học, không thay
Output Contract. Đây là schema fixture nguồn, **chưa phải GoldCase cho scorer**.
TV2 chỉ hỗ trợ biến đổi điểm phần trăm cho tỷ lệ; D203 là ca số học mở rộng cần
ghi khả năng biểu đạt lúc bàn giao. Không báo accuracy từ các fixture này.

## Chạy kiểm tra

```powershell
node benchmark/phase2/build-dev.mjs
node benchmark/phase2/validate.mjs
node --test benchmark/phase2/validate.test.mjs
```

## Lưu và khóa Test

Theo lựa chọn của Hiền, dùng `benchmark/test/phase2/` cục bộ, đã Git ignore.
Không lưu câu Test trong script công khai, không `git add -f`. Ignore không xóa file
đã tracked và không ngăn người có quyền đọc máy. Trước push:

```powershell
git check-ignore -v benchmark/test/phase2/cases.json benchmark/test/phase2/lock.json
git ls-files benchmark/test
```

Thư mục hiện chỉ có ghi chú trạng thái, **không có Test giả để đủ số lượng**.
Khi có câu thật, lưu cases.json theo schema Dev với split=test, họ độc lập.
source_refs của số thật phải có document_sha256, page (1-based), cell; bổ sung URL,
phiên bản, kỳ, đơn vị, scope để tra lại. Không dùng biến thể đổi mã/kỳ của pilot.

Người thực sự review ngữ nghĩa ghi review.json gồm family_separation_reviewed_by,
pilot_variants_excluded=true và cases_sha256 của chính file cases.json.
Không điền thay người chưa review. Khóa bằng:

```powershell
node benchmark/phase2/validate.mjs lock
```

Lệnh yêu cầu Dev+Test ≥100, kiểm tra cấu trúc/nhãn nhóm; không tự chứng minh hết
paraphrase, độ đúng PDF hay độc lập người review. Sửa sau khóa làm hash khác:
phải lập phiên bản mới và review lại, không ghi đè khóa.

## Còn thiếu để hoàn tất

1. Bằng chứng Phase Gate 1: kiểm nguồn Gold, tấn công bộ chấm, chạy pilot thật.
2. Snapshot/PDF đúng bộ mã, phiên bản/ngày công bố, danh mục chỉ số chính thức.
   data/pilot và data/snapshots hiện chỉ có .gitkeep.
3. Tra/tính lại pilot đổi VNM→MWG, CTG→TCB và toàn bộ ROE cổ đông mẹ;
   không đổi nhãn roe_total thành roe_ttm rồi giữ số cũ.
4. Câu nguồn thật để đạt ≥100, chia theo họ và Gold độc lập từ PDF; đối chiếu
   snapshot đã khóa. 20 câu hiện tại chỉ là phần chuẩn bị, không cộng pilot cũ vào.
5. TV5 gán nhãn độc lập, kiểm mẫu, tính kappa/xử lý bất đồng, rồi nghiệm thu Gold.

origin/linh tại 279ffa5 có báo cáo/test tích hợp 30 GoldCase và sửa warning phải đủ
ticker+kỳ; đã đọc báo cáo, chưa merge và chưa chạy Python tại máy này. Báo cáo nêu
nghi vấn FY2024 HPG lệch 500 VND (...387 so với ...887), cần kiểm ảnh PDF trước tái
sử dụng; chưa coi là lỗi xác nhận. Không đánh dấu thay Hiền/TV5 đã tự kiểm hoặc ký.
