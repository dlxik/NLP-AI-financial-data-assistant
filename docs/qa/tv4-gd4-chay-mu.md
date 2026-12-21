# TV4 · Chuẩn bị chạy mù GĐ4

Ngày 21/12/2026 · [Kế hoạch vòng 2](ke-hoach-vong-2-gd4-20261221.md) · [Bàn giao Dev](tv4-gd4-ban-giao.md)

**Trạng thái hiện tại** — Đã thử quy trình bằng dữ liệu giả lập. Chưa phê duyệt Gold, chưa chạy mô hình trên 36 câu giữ riêng. Kết quả dưới đây chỉ kiểm tra quy trình.

## 1. Rà trước khi khóa

| Việc TV4 đã kiểm | Kết quả |
|---|---|
| Bộ câu và hành động | 36 câu thuộc 9 họ, gồm 30 câu số, 3 thiếu dữ liệu và 3 hỏi lại |
| Tính lại từ Snapshot v2.0 | 30/30 kết quả số trong dung sai khi tính lại bằng Decimal. Đã kiểm kỳ, phạm vi, công thức và đầu vào thiếu. Vẫn cần đối chiếu với báo cáo gốc. |
| Đơn vị | Đề xuất sửa hai nhãn số lần theo Output Contract. Giá trị, dung sai và câu hỏi giữ nguyên. Chưa áp dụng lên bản Linh đang rà. |
| Sáu cặp đối lập | 12 câu riêng biệt, mỗi cặp cùng mã, kỳ, họ và đơn vị. Chênh lệch đáp án vượt tổng dung sai. |
| Trùng nhiệm vụ | So văn bản chuẩn hóa với 157 câu trước đó và trong tập. Thử phép tính trên 8 bảng giả lập với Dev mới và Test cũ. Chưa thấy trùng theo các phép kiểm này. Linh cần rà trùng nghĩa độc lập. |

Các tệp riêng nằm ở `runs/phase4/tv4-v1/`. Thư mục `holdout/` là bản ban đầu. `holdout-proposal-dec20/` chứa đề xuất, sổ kiểm, phép tính lại và hash. Chỉ so sánh hai bộ nhãn sau khi nhận phiếu ban đầu của TV5. Không gửi bản đề xuất cùng phiếu trống. Khi Chi đổi Snapshot cần tính và kiểm lại cả 36 câu.

Ba câu hỏi lại đã sửa trong gói rà v1.1 ngày 21/12. Dùng phiếu tương ứng với bản này. Chờ nhãn độc lập của Linh trước khi bổ sung kỳ vào Gold 36 câu. Khi Lanh gửi ví dụ prompt mới, TV4 chỉ phản hồi trùng hoặc không trùng.

### Hai bộ diễn đạt lại trên Dev

Từ gói Dev v1.1 và dữ liệu nội bộ, tạo thư mục mới bằng lệnh sau.

```powershell
python scripts/tv4_round2.py runs/phase4/tv4-round2/build-01
```

Gửi Lanh riêng `dev27-a.zip` và tệp SHA-256 đi kèm. TV4 dùng thêm `--include-private` ở thư mục mới để đóng gói B, giữ riêng tới khi hoàn tất v0.8. Từng bộ dùng lại ID của Dev gốc, cần tách thư mục log. Gold chỉ thêm danh sách kỳ đề xuất. Gửi Linh `period-review.json` và `dev38-roe-periods.json` để rà 27 + 5 câu, đặc biệt D414 và D427 tạm giữ FY. Chưa áp dụng quy tắc chấm mới khi chưa duyệt.

## 2. Kiểm thử bằng dữ liệu giả lập

Chạy từ gốc repo trong môi trường Python của dự án. Mỗi phiên dùng một thư mục mới dưới `runs/`.

```powershell
python scripts/tv4_blind.py smoke runs/phase4/synthetic-check-01
python scripts/tv4_blind.py verify runs/phase4/synthetic-check-01
python scripts/tv4_score_view.py runs/phase4/synthetic-check-01 runs/phase4/synthetic-view-01
python -m pytest -q tests/test_tv4_blind.py tests/test_tv4_round2.py tests/test_tv4_phase4.py tests/c22 tests/evaluation
```

Giao thức `tv4-gd4-2` chạy 252 lượt. B0 chạy 36 lượt. C2.1 và C2.2 mỗi bản chạy 108 lượt repair với 36 câu × 3 seed (11, 22, 33), tối đa 3 lần gọi mỗi lượt. Không thử lại ở tầng HTTP. Hết thời gian được ghi là lỗi kỹ thuật `timeout` rồi chuyển sang lượt kế tiếp. Bộ chấm nhận tên pipeline C2.1 và C2.2 cho phiên mới, giữ cách đọc tên C của phiên cũ.

Giả lập cố ý trả JSON lỗi ở seed 33 cho hai bản C. Dự kiến 180 lượt thu được đầu ra và 72 lượt lỗi. Khi tạo bảng chấm, mỗi lượt repair sinh thêm một dòng first_pass có `derived_from`. Nếu chỉ gọi một lần thì giữ kết quả lần đó, kể cả timeout. Nếu gọi nhiều lần thì lần đầu bị từ chối, ghi `first_pass_rejected` và để trống output. Chỉ tính chi phí trên lượt thực.

## 3. Trước khi chạy thật

Chờ hai lần chạy 7B cùng đạt ít nhất 19/27 đúng và tối đa 2/27 sai âm thầm, rà mức giảm trên bộ diễn đạt lại và hồi quy Dev 38 theo mục 7. Chốt timeout với Lanh và kiểm hồ sơ 52 báo cáo nguồn với Chi, Linh. Bản draft lưu `scorer-files.json` gồm hash 6 tệp. Khi khóa, giữ hash tổng của đúng phiên bản Linh đã duyệt. Thay đổi mã cần lập lại bản nháp.

1. Chi xác nhận nguồn. Hiền và Linh giữ lại nhãn ban đầu, đối chiếu bất đồng, chốt Gold và danh sách cặp. Lưu các tệp này ngoài thư mục runner.
2. Cúc và Lanh bàn giao báo cáo Dev, cấu hình và phiên bản model. Đối chiếu N7 trên Dev mới và 38 câu cũ. Lưu biên bản quyết định kèm mã băm trọng số model và môi trường. Tên model Ollama có thể được gán lại, cần so digest trên máy chạy trước phiên.
3. TV5 xác nhận scorer, quy tắc đơn vị, định dạng log và phép so sánh. TV4 chỉ nhận hash Gold và scorer ở bước chạy.
4. TV4 dùng lệnh dưới với đúng ba tệp đã chọn. Ví dụ giả định nhóm đã đặt bản sao riêng ở `runs/phase4/approved-input/`. Runner chỉ đọc ba trường question_id, question, question_date của mỗi câu.

```powershell
$inputs = @('--questions','runs/phase4/approved-input/questions.for-runner.json','--facts','runs/phase4/approved-input/facts.csv','--config','runs/phase4/approved-input/config.json')
python scripts/tv4_blind.py draft runs/phase4/gate-01 @inputs
```

Bản nháp ghi hash câu, dữ liệu, cấu hình, danh mục doanh nghiệp, quy tắc, mã Python và lịch chạy. Khi đủ bằng chứng, TV4 và TV5 tạo bản riêng `lock.approved.json`, ghi ba hash SHA-256 của Gold, scorer và biên bản vào gold_sha256, scorer_sha256, decision_sha256. Xác nhận ba điều kiện tv5_reviewed, dev_passed, snapshot_confirmed và đặt stage thành approved. Hai bên lưu hash của chính tệp này qua kênh riêng. Các trường xác nhận là khai báo của nhóm, runner không xác thực chữ ký hay tự kiểm nội dung biên bản.

## 4. Thu và bàn giao

Chỉ dùng lệnh live sau khi khóa. Biến môi trường TV4_LOCK_SHA256 lấy từ hash Linh đã đối chiếu. Runner giới hạn ở Ollama cục bộ với cấu hình đã khóa. Nếu phiên dừng thì giữ nguyên thư mục và báo nhóm trước khi quyết định chạy lại.

```powershell
python scripts/tv4_blind.py live runs/phase4/session-01 @inputs --lock runs/phase4/gate-01/lock.approved.json --lock-sha256 $env:TV4_LOCK_SHA256
python scripts/tv4_blind.py verify runs/phase4/session-01
```

Gửi riêng TV5 `live-tv5.zip` và `.zip.sha256`. ZIP chứa plan.json, custody.json, collected.jsonl, collection.json. Lưu raw.jsonl và details.jsonl cục bộ để đối chiếu khi cần. TV5 kiểm SHA và chấm bằng Gold đã khóa. Không chia sẻ log nhóm chung. Không dùng gói synthetic để chấm chính thức.

## 5. So sánh sau chấm

Sau khi kiểm hash ZIP và giải nén, TV5 chạy lệnh đầu để tạo `score-plan.json`, `score-rows.jsonl` cùng `score-manifest.json`. Dùng hai tệp dữ liệu này để chấm. TV5 xuất JSONL riêng gồm đủ 468 dòng. Mỗi dòng có job_id, question_id và bốn trường boolean từ CaseScore là behavior_correct, answered, wrong_answer, silent_wrong. Không suy từng nhãn từ bảng tổng hợp. TV4 chạy lệnh thứ hai trên thư mục phiên gốc khi nhận quyết định.

```powershell
python scripts/tv4_score_view.py runs/phase4/extracted-01 runs/phase4/score-view-01
python scripts/tv4_compare.py runs/phase4/session-01 runs/phase4/tv5-decisions.jsonl runs/phase4/comparison-01
```

Công cụ ghép 216 cặp C2.1/C2.2 theo câu, seed và chế độ. B0 được kiểm đủ 36 dòng riêng. Bảng CSV có chuyển biến hành vi, trả đúng, sai âm thầm, chi phí nếu có, số lần gọi, token và độ trễ. Báo riêng first_pass và repair. Phân biệt 36 câu với số lượt lặp. Đối chiếu bảng điểm TV5 và báo bootstrap theo họ, không tính faithfulness nếu chưa có thí nghiệm hoán đổi.

Trong `first-error-review.json`, rà mỗi lượt thực sai một lần. Đối chiếu trace, lời giải và ô nguồn từ bước đầu tiên. Ghi bước mong đợi, bước quan sát được, loại lỗi (hiểu đề, truy vấn, tính toán, đơn vị, xuất kết quả hoặc hạ tầng), nguồn và người rà. Để trống bước nếu thiếu bằng chứng. Lần đầu bị từ chối nhưng sửa thành công có thể rà riêng từ log chi tiết.
