# TV4 — bộ Benchmark Giai đoạn 2 v1

Cập nhật 29/11/2026 trên branch `hien`: đã soạn **100 câu và Gold sơ bộ**,
chia **58 Dev / 42 Test**, khóa hash danh sách Test bản nháp tại máy Hiền.
**Chưa nghiệm thu Phase Gate 2**: còn review độc lập của TV5 và đối chiếu Snapshot v1.0 của nhóm.

## Phạm vi đã thực hiện

- Hiền chốt FPT, HPG, MWG, VCB, TCB và ROE cổ đông mẹ.
- 5 PDF nguồn cố định, 80 ô được trợ lý đọc từ ảnh: trang/dòng/cột, đơn vị,
  phiên bản và SHA256 ở `sources.json`, `source-cells.json`.
- 20 câu Dev giả lập có nhãn rõ, 6 cặp đối lập; 38 câu Dev từ PDF thật.
- 42 câu Test từ dữ liệu thật và Gold sơ bộ lưu cục bộ, không đưa lên Git.
- 78 Gold số từ dữ liệu thật được tính lại bằng bộ số hữu tỷ BigInt độc lập
  với script sinh câu; Gold hành động có lý do và nhãn mơ hồ.
- Không gọi Semantic Layer của TV2 để sinh Gold, không ghi thay xác nhận người thật.

Dev dùng 5 mã pilot, các câu cơ bản và cặp đối lập. Test là nhóm bài toán kết hợp
phép toán; họ/template/tình huống đã tách khỏi Dev và pilot. Những họ có quan hệ
ngữ nghĩa gần nhau trong Test được giữ cùng split. Đây là kiểm tra khả năng kết hợp
trên chỉ số cơ sở và tài liệu có thể đã thấy, **không** phải kiểm tra mã/doanh nghiệp,
chỉ số hay dữ liệu hoàn toàn chưa thấy. TV5 cần rà lại ranh giới họ theo ngữ nghĩa;
không coi khác family_id là đủ chứng minh không rò rỉ.

## Bàn giao Dev

- `benchmark/dev/phase2/cases.json`: 20 câu giả lập; không coi SYN_* là mã thật.
- `benchmark/dev/phase2/real-cases.json`: 38 câu từ PDF với đầu vào, Gold,
  công thức, source_cell_ids và source_refs.
- Mỗi câu là fixture trên đầu vào được cấp. Không tự chọn báo cáo mới nhất.
- Schema hiện là gói benchmark của TV4; cần adapter nếu đưa trực tiếp vào
  GoldCase/runner TV3–TV5. Không công bố accuracy từ việc tự so Gold với Gold.
- Tỷ lệ là ratio; điểm phần trăm là pp trong phần số thật. Bộ giả lập giữ pct,
  percentage_point theo câu hỏi. D203 là phép số học mở rộng, TV2 chưa hỗ trợ
  biến đổi tương đối trên tỷ lệ; cần ghi giới hạn biểu đạt khi chạy B0.

Nguồn hiện có số năm 2024 và so sánh 2023; TTM tại cuối 2024 được tính từ số cả năm.
Đây là bộ bằng chứng TV4, không thay thế Snapshot VN30 >=5 năm của TV1.
Ngày công bố lịch sử chưa được xác minh: không dùng bộ này để tuyên bố kiểm thử
point-in-time hoặc chọn latest đã hoàn tất. Phiên bản khác nhau giữa doanh nghiệp
được chỉ rõ trong từng câu; không ghép số từ nhiều phiên bản cho một phép tính.

## Kiểm tra và tái tạo

```powershell
node benchmark/phase2/build-evidence.mjs
node benchmark/phase2/build-dev.mjs
node benchmark/phase2/build-real-dev.mjs
node benchmark/phase2/validate.mjs
node benchmark/phase2/audit-benchmark.mjs
node --test benchmark/phase2/validate.test.mjs benchmark/phase2/audit-benchmark.test.mjs benchmark/phase1/export-evaluation.test.mjs
```

build-evidence cần PDF cục bộ đúng đường dẫn trong sources.json. Các PDF không được
commit. audit-benchmark cần cả thư mục Test riêng tại máy Hiền; clone công khai
chỉ chạy validator Dev và unit test. Không đưa Test lên Git để làm CI chạy được.
Báo cáo công khai `audit-summary.json` chỉ có số lượng/trạng thái tổng hợp.

## Test riêng và khóa

Theo lựa chọn của Hiền, `benchmark/test/phase2/` nằm trong dự án nhưng bị ignore.
Câu hỏi, Gold, script sinh Test và ghi chú review đều ở đó. Không dùng git add -f,
không gửi toàn bộ thư mục máy cho TV2/TV3. Ignore không phải phân quyền hệ điều hành.

`questions.lock.json` là khóa nháp do trợ lý tạo: hash của questions.json, cases.json
và gold.json. Chạy audit-benchmark để phát hiện thay đổi. Trạng thái human/TV5 còn null.
Không gọi đây là niêm phong Gold được nhóm nghiệm thu. Khi sửa câu phải tạo phiên bản
mới và xem lại tác động split; không ghi đè khóa cũ.

Công cụ `node benchmark/phase2/validate.mjs lock` vẫn dành cho bước khóa có review
độc lập: review.json phải ghi người thực sự review họ, pilot_variants_excluded=true
và cases_sha256 khớp file. Chưa tạo review này thay Hiền/TV5.

## Việc cần trước nghiệm thu

1. TV5 đọc/gán nhãn độc lập, rà mẫu PDF và ranh giới họ, tính kappa, xử lý bất đồng.
2. Đối chiếu câu/Gold với Snapshot v1.0 đã khóa của TV1 và quy tắc đã thống nhất.
3. Chốt adapter/đơn vị/token cảnh báo với runner và scorer; chạy Dev thực tế.
4. Khóa có review và niêm phong Gold chính thức. Phase Gate 1/2 chưa được tự ký.

## Sửa lỗi nguồn pilot

Đã đọc lại ảnh trang PDF 6 HPG: doanh thu FY2024 là **138.855.112.131.387 VND**,
không phải ...887. Sửa build.mjs và audit.mjs, tái tạo P07/P10/P20/P30 cùng bản xuất.
Đây là sửa chép số 500 VND; không đổi ROE tổng của pilot lịch sử thành ROE mẹ.
Xem `SOURCE_CORRECTION_2026-11-29.md`. Các xác nhận người thật không được tự nâng cấp.
