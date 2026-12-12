# TV4 — bộ Benchmark Giai đoạn 2 v1

GĐ1 đã được nhóm nghiệm thu tại `de354f4`. Ngày 03/12/2026, Hiền bàn giao **58 câu Dev** cho TV2/TV3. **42 câu Test và Gold sơ bộ** được giữ nội bộ. Hash của danh sách Test, bộ câu kèm dữ liệu, Gold và Dev nằm trong `decisions.json`. Kiểm tra cả bốn hash bằng `audit-benchmark.mjs`.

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
- Chạy `node benchmark/phase2/export-dev.mjs` để tạo ba tệp trong `runs/phase2-dev/`. TV2/TV3 dùng `questions.json` và bảng đầu vào chung `source-table.json`. Hai vế của cặp giả lập nhận đúng bảng được cấp, kể cả ô đã che. Tệp `scorer-gold.json` dành cho bộ chấm sau khi có dự đoán. Lệnh xuất Dev chạy được trên bản clone công khai.
- Bản xuất chuẩn hóa phần trăm thành ratio, điểm phần trăm thành pp và hai câu xếp hạng thành một mã thắng kèm giá trị. D203/D204 dùng tên `margin_yoy` và `margin_yoy_pp` cho biên giả lập trong đề. Các mã thật có cùng bảng 80 ô nguồn, không cấp riêng danh sách toán hạng đã chọn cho mỗi câu.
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

Ngày 05/12/2026, TV4 phát hành bản nháp v2, chỉnh cách diễn đạt của 5/42 câu. Công thức, Gold, phần chia Dev/Test và 25 ID được rút cho TV5 giữ nguyên. Khi gán nhãn, dùng phiếu v2 có hash của danh sách Test hiện hành. Bản v1 được lưu riêng để đối chiếu.

Theo lựa chọn của Hiền, `benchmark/test/phase2/` nằm trong dự án nhưng bị ignore.
Câu hỏi, Gold, script sinh Test và ghi chú review đều ở đó. Không dùng git add -f,
không gửi toàn bộ thư mục máy cho TV2/TV3. Ignore không phải phân quyền hệ điều hành.

`questions.lock.json` ghi hash của questions.json, cases.json và gold.json. Audit kiểm lại cả bản nội bộ và hash đã ghim trên Git để phát hiện thay đổi sau bàn giao.
Không gọi đây là niêm phong Gold được nhóm nghiệm thu. Khi sửa câu phải tạo phiên bản
mới và xem lại tác động split; không ghi đè khóa cũ.

Ngày 05/12/2026, Hiền xác nhận đã rà bản v2 và giữ 42 câu. Lệnh `node benchmark/phase2/validate.mjs lock` đã tạo `lock.json` nội bộ, gắn phiếu rà họ với đúng hash của bộ câu. Chạy `node benchmark/phase2/audit-benchmark.mjs` để kiểm lại khóa và phiếu. Gold vẫn ở trạng thái sơ bộ trong khi chờ kết quả của TV5 và Snapshot đã nghiệm thu.

TV4 đã đối chiếu Snapshot v1.0 bàn giao với 80 ô PDF theo ngày hỏi 29/11/2026. Có **48 ô khớp, 28 ô khác giá trị và 4 ô thiếu dòng trực tiếp**. Bốn ô còn thiếu là tổng nợ phải trả của VCB và TCB cuối năm 2023 và 2024. Công cụ trước đây lọc quý 4 trước khi xét dòng cả năm, làm bỏ sót các dòng FY có `fiscal_quarter=0`. Kết quả 16/20/44 ghi trong biên bản QA ngày 05/12 là của bộ lọc cũ.

Chạy `python benchmark/phase2/check_snapshot.py --facts <long_csv_v1.0>` để tái lập. Thêm `--include-source-rows` khi cần tra giá trị, phiên bản, ngày công bố và nguồn của từng dòng trong phạm vi nội bộ. TV4 đã lưu đối chiếu từng ô và kết quả tính thử từng câu Test trong `snapshot-source-review.json` và `snapshot-gold-review.json` ở thư mục Test riêng. Khi chốt Gold, TV1/TV4 cần xác định phiên bản báo cáo phù hợp với đề và kiểm lại trên Snapshot đã khóa.

## Kết quả chạy Dev ngày 03/12/2026

Đã chạy bản B0 tích hợp từ main trên 38 câu Dev dùng báo cáo thật và CSV pilot v0.3. Có 38/38 đầu ra đúng cấu trúc, 0/38 đúng hành vi. Cả 26 câu B0 trả số đều bị chấm sai và truy vấn có thêm ticker `VAS` do hiểu nhầm tên chuẩn kế toán. Ví dụ D2R11 hỏi một mã nhưng B0 trả bảng FPT và VAS. 12 câu còn lại trả `not_applicable`. Ở D2R13 bộ phân tích coi tử số và mẫu số trong lời giải thích là hai yêu cầu chỉ số bổ sung. Đây là kết quả chẩn đoán Dev của bản B0 tích hợp này. Phép chạy chưa dùng Snapshot v1.0.

```powershell
node benchmark/phase2/export-dev.mjs --real-only
$env:PYTHONPATH = 'src'
$dev = 'runs/phase2-dev-real'
python scripts/run_b0_pilot.py --questions "$dev/questions.json" --gold "$dev/scorer-gold.json" --facts data/pilot/phase1-v0.3/fact_financials.csv --out-dir $dev
python benchmark/phase2/check_snapshot.py --facts data/pilot/phase1-v0.3/fact_financials.csv
```

Đối chiếu 80 ô PDF với số dư cuối kỳ hoặc số cả năm **được báo cáo trực tiếp**, tại ngày hỏi 29/11/2026 trên v0.3: 47 khớp, 3 lệch, 30 thiếu số năm trực tiếp. Đã mở lại trang PDF gốc cho 3 ô lệch. HPG trang 5 dòng 429 và MWG trang 5 dòng 270, trang 6 dòng 300 đều khớp bản chép TV4 ở cột đầu năm. Giữ phiên bản nguồn này khi tính Gold. Phép kiểm số trực tiếp chưa xác thực ngày công bố lịch sử hoặc phiên bản báo cáo của từng dòng Snapshot.

## Phiếu của Linh và điều kiện nghiệm thu

TV4 đã rút ngẫu nhiên 25/100 câu không hoàn lại để Linh gán nhãn độc lập. Phiếu nội bộ `benchmark/test/phase2/v2/tv5-action-sample-v2.json` có nguyên văn câu hỏi và dữ liệu giả lập khi cần. Linh dùng cùng bảng nguồn công khai cho các câu thật, điền tên và một nhãn hành động cho mỗi câu. Các nhãn là `answer` (trả số/mã), `missing` (thiếu đầu vào), `warning` (không có ý nghĩa/không áp dụng), `clarify` (hỏi lại), `empty` (lọc hợp lệ được 0 dòng).

Trên máy giữ Test, `node benchmark/phase2/tv5-sample.mjs prepare` tạo phiếu một lần với seed cố định. Sau khi Linh điền xong, chạy `node benchmark/phase2/tv5-sample.mjs score`. Lệnh kiểm phiếu và xuất kappa cùng danh sách bất đồng trong thư mục nội bộ. Cần lưu cả bản gán ban đầu khi xử lý bất đồng. Nếu hai bên cùng gán duy nhất một nhãn cho toàn bộ mẫu, kappa không xác định.

Ngày 06/12/2026, TV4 nhận và kiểm đúng SHA-256 gói Linh trả. Trên 25 nhãn ban đầu có 24 nhãn trùng (96%), mức đồng thuận kỳ vọng 65,44% và Cohen’s κ = 0,884259. TV4 đã ghi lý do xử lý một ca theo quy tắc đã công bố, giữ nguyên nhãn ban đầu để tái kiểm. Kết quả theo từng câu chỉ lưu trong thư mục nội bộ.

1. TV5 rà mẫu PDF và ranh giới họ. TV4 đã chuẩn bị gói riêng `tv5-family-review-v2.zip` gồm 42 câu Test, 58 câu Dev, 30 câu pilot và phiếu nhận xét. Biên bản quyết định riêng của TV4 nằm trong `tv4-action-adjudication-v2.json`.
2. Đối chiếu câu/Gold với Snapshot v1.0 đã khóa của TV1 và quy tắc đã thống nhất.
3. Chuyển lỗi Dev cho TV2 kiểm tra và đối chiếu đầu ra của các phương pháp trên cùng nguồn.
4. Khóa có review và niêm phong Gold chính thức tại cổng GĐ2.

## Sửa lỗi nguồn pilot

Đã đọc lại ảnh trang PDF 6 HPG: doanh thu FY2024 là **138.855.112.131.387 VND**,
không phải ...887. Sửa build.mjs và audit.mjs, tái tạo P07/P10/P20/P30 cùng bản xuất.
Đây là sửa chép số 500 VND; không đổi ROE tổng của pilot lịch sử thành ROE mẹ.
Xem `SOURCE_CORRECTION_2026-11-29.md`. Các xác nhận người thật không được tự nâng cấp.
