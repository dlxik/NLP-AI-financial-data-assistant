# TV4 — vận hành Giai đoạn 3

Ngày 02/12/2026: đã có công cụ lập lịch Test mù, thu kết quả và quản lý chẩn đoán.
**Chưa chạy thí nghiệm chính thức.** Không có điểm B0/A/B/C hay lỗi thực nghiệm để
gán truy vấn chuẩn. 6 test công cụ dùng fixture giả, không sử dụng Test chính.

## Bằng chứng và đầu vào còn thiếu

Đã fetch origin và kiểm tra nhánh Lanh tại e12e55d: có adapter B0 và tích hợp
pilot 30 câu, nhưng configs/llm.pilot.json vẫn provider=mock, model/API=TBD_TEAM_LOCK.
Không tự coi pilot là bản đóng băng của A/B/C. Không merge thay phần việc của Lanh.
Test Giai đoạn 2 có 42 câu khóa nháp; review độc lập và Snapshot v1.0 chưa nghiệm thu.

| Bàn giao | Cần có trước chạy Test chính |
|---|---|
| TV1 | Snapshot v1.0, file cụ thể và SHA256, biên bản kiểm tra |
| TV2/TV3 | Artifact bất biến B0/A/B/C; version/hash; prompt A/B/C và hash |
| TV3 | Cùng provider/model/model version/API version/temperature/max tokens; adapter giao thức bên dưới |
| TV4/TV5 | Review họ, Gold, Phase Gate 2; gắn xác nhận đúng hash câu hỏi/Gold/snapshot |
| Môi trường | Sandbox/container chỉ đọc snapshot, không được đọc Gold hoặc thư mục người giữ Test; người kiểm tra xác nhận |

Công cụ không phải sandbox và không tự xác thực chữ ký người review. Không điền
tên người chưa thực hiện việc. Tách gói câu hỏi khỏi Gold chỉ ngăn rò qua payload,
không ngăn process có quyền đọc cả ổ đĩa. Chạy trong môi trường đã cô lập của TV3.

## Chuẩn bị lượt chạy

Copy config.template.json vào runs/phase3-config.json (được ignore), điền các đầu vào
đã bàn giao; không lưu API key. Seeds 11/22/33, temperature=0, max tokens=1024 và
repair_max_calls=3 là **đề xuất**, cần nhóm chốt trước khi đóng băng config.
Artifact nên là container image archive hoặc gói có toàn bộ dependency lock; hash
một script không chứng minh dependency hay API phía nhà cung cấp bất biến.

```powershell
node benchmark/phase3/protocol.mjs prepare runs/phase3-config.json benchmark/test/phase2/v2/questions.json benchmark/test/phase2/v2/gold.json runs/phase3/experiment-001
```

Lệnh từ chối config thiếu xác nhận/hash, file thay đổi, model mock/TBD, cấu hình
A/B/C khác nhau, seed lặp, hoặc thư mục chạy đã tồn tại. Nó chỉ lập lịch, không gọi
LLM hoặc tự gửi câu hỏi cho thành viên khác. Với 42 câu và 3 seed, dự kiến 798 job:
B0 42; mỗi A/B/C có 126 lượt đầu và 126 lượt chế độ tự sửa.
Mỗi job là một lần chạy độc lập, không nối hội thoại giữa câu hay giữa chế độ.

Các file trong thư mục phiên:

- plan.json: đầy đủ job_id/method/mode/run/seed và ngân sách gọi.
- config.json: cấu hình đã đóng băng và hash artifact.
- questions.for-runner.json: chỉ question_id, question, question_date.
- custody.json: hash bảo vệ ba file trên.

Chỉ cấp packet câu hỏi và **toàn bộ snapshot đã chốt** cho môi trường runner;
không cấp danh sách ô được chọn theo Gold, family_id, candidate label hay công thức.
Không cấp config/plan có đường dẫn kho Gold cho model. Pipeline được cung cấp công
thức/schema chung theo thiết kế phương pháp, không có đáp án từng câu.

## Giao thức thu kết quả — TV3 cần adapter

Mỗi job xuất một dòng JSONL với job_id, method, mode, run, seed, question_id,
raw_response (chuỗi gốc), output (Output Contract TV3 hoặc null), error_type
(null hoặc lỗi thực thi), execution_meta:

```json
{
  "latency_ms": 100,
  "num_llm_calls": 1,
  "prompt_tokens": 50,
  "completion_tokens": 20,
  "total_tokens": 70
}
```

Số minh họa trên không phải số đo. Với tự sửa, raw_response phải giữ đủ mọi phản hồi
(có thể mã hóa mảng transcript thành chuỗi), metadata cộng mọi lần gọi kể cả lỗi.
Lưu thêm request/response, model version thực nhận, thời gian, lỗi và chi phí nếu có
trong record gốc; collector giữ nguyên các trường bổ sung. Không tính cost=0 khi chưa biết.
Budget là tổng số lần gọi: lượt đầu <=1; repair <=repair_max_calls; B0=0.
Collector phát hiện vượt budget sau chạy, không thể cưỡng chế budget thay runner.

```powershell
node benchmark/phase3/protocol.mjs collect runs/phase3/experiment-001 runs/phase3/experiment-001/raw.jsonl
```

Collector giữ bản raw.received.jsonl, xuất collected.jsonl và collection.json.
Không bỏ job thiếu log, timeout, parse error hoặc metadata sai: mỗi job luôn còn một dòng.
Trùng/không rõ job_id và dòng JSONL hỏng bị từ chối để người vận hành sửa log có truy vết.
Không đổi lỗi hệ thống thành missing_data và không tự bịa token/latency.
Phân biệt collected/invalid_record/execution_error/missing_record; collected chỉ
chứng minh giao thức thu, chưa chứng minh Output Contract đúng hoặc đáp án đúng.
TV5 phải giữ đầy đủ mẫu số, chạy validator/scorer và quy tắc chấm lỗi đã chốt.
Không gộp các lượt thành các câu độc lập để làm thống kê.

## Tập chẩn đoán và truy vấn chuẩn

Sổ ghi riêng tại runs/phase3/diagnostics/register.json, chưa có ca thực nghiệm.
Mỗi record mới cần id DX..., split=diagnostic, origin_split=dev hoặc test,
origin_job_id, origin_log_sha256, observed_error, question, created_by, created_at,
status=pending_annotation. Không thêm câu mới vào Test đã khóa.

```powershell
node benchmark/phase3/diagnostics.mjs runs/phase3/diagnostics/register.json runs/new-diagnostic.json runs/phase3/experiment-001/collected.jsonl
```

Lệnh kiểm hash log và job gốc, từ chối trùng ID. Với lỗi Dev, ghi log riêng cũng phải
có job_id; không ghi nhận câu tự nghĩ ra thành lỗi đã quan sát. Nếu ca có nguồn Test,
giữ kín tới khi nhóm cho phép giải mã; không đưa nội dung vào báo cáo công khai.

Khi người gán nhãn đã tính độc lập, bổ sung annotated_by, source_cell_ids,
expected_result và gold_query: cây JSON với op=input/cell_id, constant/value hoặc
add/subtract/multiply/divide với hai args. Đây là **đề xuất định dạng trung gian**,
chưa phải DSL đã được C của TV2 chấp nhận. Không tự chạy biểu thức bằng eval.
Trạng thái reviewed cần reviewed_by khác annotated_by. Chỉ khi TV2 có bộ chạy truy vấn
chuẩn mới có thể chạy lại và phân tách lỗi hiểu câu với lỗi thực thi/dữ liệu.

## Kiểm tra công cụ và bàn giao

```powershell
node --test benchmark/phase3/protocol.test.mjs
node benchmark/phase2/audit-benchmark.mjs
git ls-files benchmark/test runs
```

6 test gồm chống lộ payload, lịch chạy/call budget, cấu hình không hợp lệ, log thiếu/lỗi,
nguồn chẩn đoán, và chuẩn bị→thu log end-to-end có kiểm hash/chống ghi đè. Chưa có
kiểm thử với LLM thật. status.json ghi tiến độ và đầu vào còn chờ. Phần public chỉ chứa
công cụ/tài liệu; kết quả thô, truy vấn ca Test và Test/Gold đều giữ cục bộ. Không tự
gửi cho TV5 bằng email/chat; Hiền bàn giao riêng khi kết quả thật đã có.

## TV5 — chuẩn bị chấm kết quả (07/12/2026)

TV5 đã nhận và kiểm hash ZIP Test/Gold v2 cùng ba tệp niêm phong trong ZIP; gói và phiếu được giữ riêng dưới `benchmark/test/` (Git ignore). Chưa có cấu hình chạy chính thức hoặc log Test mù; không dùng Test để chỉnh bộ chấm. Công cụ mới chỉ được thử với fixture giả.

`scripts/prepare_phase3_scorer_gold.py` chuyển Gold của TV4 sang schema bộ chấm mà **không sửa ZIP niêm phong**. Bản Gold của TV4 không có `metric`/`answer_type`; công cụ bắt buộc một mapping `metric_by_family` đã được người có trách nhiệm rà và từ chối đoán theo câu hỏi hoặc dự đoán của model. Mapping và Gold chuyển đổi đều phải lưu trong thư mục Git ignore. Sau khi nhóm chốt Output Contract, điền mapping riêng và tạo Gold cho bộ chấm:

```powershell
python scripts/prepare_phase3_scorer_gold.py --handoff benchmark/test/phase2/v2/tv4-tv5-test-gold-v2-handoff.zip --seal benchmark/test/phase2/v2/tv4-test-gold-v2-seal.json --mapping benchmark/test/phase2/v2/tv5-metric-map.reviewed.json --output runs/phase3/tv5-scorer-gold.json
```

Sau khi TV4 chạy mù và `protocol.mjs collect` xuất `collected.jsonl`, TV5 kiểm hash plan/log/Gold và chấm từng job, giữ cả lỗi/mất log trong mẫu số:

```powershell
python scripts/score_phase3.py --session runs/phase3/experiment-001 --handoff benchmark/test/phase2/v2/tv4-tv5-test-gold-v2-handoff.zip --seal benchmark/test/phase2/v2/tv4-test-gold-v2-seal.json --scorer-gold runs/phase3/tv5-scorer-gold.json --mapping benchmark/test/phase2/v2/tv5-metric-map.reviewed.json --pairs benchmark/test/phase2/v2/tv5-consistency-pairs.json
```

Báo cáo riêng trong `runs/` gồm 4 đại lượng theo run/phương pháp/họ, độ đúng 5 cặp nhất quán, phương sai giữa các run và bootstrap **theo họ** với cùng mẫu lấy lại cho mọi phương pháp. Không gộp ba run thành 126 câu độc lập. Faithfulness và ma trận lỗi chẩn đoán được đánh dấu chưa chấm cho tới khi có log/nhãn chẩn đoán tương ứng. Không commit báo cáo riêng, Gold, câu Test hay mapping.

### Phân biệt cặp và chấm chẩn đoán (12/12/2026)

`--pairs` là 5 cặp **cùng đáp số** kiểm nhất quán. Chúng không phải cặp đối lập của kế hoạch. Nếu TV4 bàn giao riêng danh sách cặp đối lập trên Test, dùng thêm `--contrast-pairs <file-json>`; bộ chấm từ chối cặp có hai Gold cùng trạng thái/giá trị/đơn vị và báo `contrast_pair_accuracy` riêng. Khi không có danh sách này, giá trị là `null`, **không** lấy độ đúng cặp nhất quán thay vào.

Sau khi TV4 lập sổ ca lỗi đã được TV5/TV4 rà độc lập và TV2 chạy truy vấn chuẩn bằng `scripts/run_diagnostic_queries.py`, TV5 chấm phần chẩn đoán riêng dưới `runs/`:

```powershell
python scripts/score_phase3_diagnostics.py --session runs/phase3/experiment-001 --score-report runs/phase3/experiment-001/tv5-score.json --scorer-gold runs/phase3/tv5-scorer-gold.json --register runs/phase3/diagnostics/register.json --diagnostic-run runs/phase3/diagnostics/run-001 --output runs/phase3/diagnostics/tv5-error-matrix.json
```

Mỗi ca phải chỉ đến `job_id` gốc và SHA-256 của `collected.jsonl` đã chấm. Báo cáo phân biệt lỗi phía hiểu/sinh truy vấn, công thức/bộ thực thi, dữ liệu/Gold lệch, truy vấn không biểu đạt được và các ca chưa đủ chứng cứ; không ép ca chưa rà vào một nguyên nhân. Test đảo giá trị hai thực thể cho faithfulness vẫn cần runner/log và Gold riêng, chưa được thay bằng ma trận lỗi này.
