# Đặc tả Phương pháp C (LLM → truy vấn JSON → bộ thực thi giới hạn)

| | |
|---|---|
| **Phiên bản** | `c-1.0` = ngôn ngữ `c-query-1.0` · bộ thực thi `c-exec-1.0` · prompt `c-prompt-1.0` (Giai đoạn 3) |
| **Người phụ trách** | TV2 |
| **Mã nguồn** | [`src/fin_assistant/method_c/`](../../src/fin_assistant/method_c/); test: [`tests/method_c/`](../../tests/method_c/) |
| **Bản đóng băng** | dựng bằng [`scripts/freeze_tv2.py`](../../scripts/freeze_tv2.py) (mục 6) |
| **Vai trò trong thí nghiệm** | LLM chỉ làm khâu **hiểu câu**. Phép tính, quy tắc số liệu và đường xuất là của chung với B0, và cùng thư viện hàm mà B gọi. So sánh C với B0 đo riêng lớp hiểu câu; so sánh C với B đo lợi ích của việc giới hạn biểu đạt (Đề cương 6.2). |

## 1. Luồng xử lý

```
câu hỏi + ngày hỏi ──► LLM (SYSTEM_PROMPT) ──► JSON c-query-1.0 ──► parse_request ──► CRequest
                                                     ▲                  │ lỗi (JSON / ngôn ngữ)
                                                     └── tự sửa ◄───────┘ (chỉ khi còn ngân sách)
CRequest ──► run_request ──► answer_from_query (chung với B0) ──► semantic.query.execute
                                                                  └─► get_metric / get_metric_multi / rank / screen
          ──► to_pipeline_output (chung với B0) ──► PipelineOutput (Output Contract v0.1, pipeline="C")
```

- **Không có biểu thức hay code.** Bộ thực thi chỉ có ba phép là `lookup`, `rank` và `screen`, và chỉ gọi bốn hàm của Semantic Layer mà B gọi trong sandbox.
- **Cùng truy vấn thì cùng đầu ra.** Nếu C và B0 sinh cùng `Query`, chúng cho cùng giá trị, kỳ, cảnh báo và `inputs[].source_ref`; test [`test_same_query_same_output_as_b0`](../../tests/method_c/test_pipeline.py) kiểm tra điều này. Hai bên chỉ khác ở siêu dữ liệu và ở `assumptions` do lớp hiểu câu ghi.

## 2. Ngôn ngữ truy vấn `c-query-1.0` ([language.py](../../src/fin_assistant/method_c/language.py))

LLM trả **đúng một** JSON object. Schema đầy đủ lấy bằng `json_schema()` và được in nguyên văn trong prompt.

### 2.1 Ba loại yêu cầu

| `kind` | Trường | Kết quả |
|---|---|---|
| `query` | `op`, `metric`, `tickers` **hoặc** `universe` (không được cả hai), `period`, `change`, `change_unit`, `order`/`top_n` (rank), `cmp`/`threshold` (screen), `assumptions` | Chạy bộ thực thi |
| `clarify` | `metric`, `tickers`, `candidates`, `reason` | `needs_clarification` |
| `unsupported` | `category`, `reason` | `not_applicable`, kèm `details.c_outcome = "unsupported:<category>"` |

`candidates` chỉ được chứa ba loại giá trị: mã chỉ số trong danh mục, nhãn kỳ, hoặc một trong các token `absolute_VND`, `relative_ratio`, `period`, `roe_basis`. Đây là từ vựng Gold của TV4.

### 2.2 Kỳ (nhãn Output Contract)

LLM ghi kỳ bằng nhãn Output Contract. Bộ chuyển `resolve_period` đổi nhãn đó thành `(period, cửa sổ)` của thư viện:

| Nhãn | Chỉ số dòng (flow / ratio_window) | Số dư (stock / ratio_stock) | `roe_ttm`, `roa_ttm` |
|---|---|---|---|
| `2024Q3` | quý | cuối quý | TTM tại quý |
| `FY2024` | lũy kế 4 quý (`ytd` tại Q4) | cuối năm | TTM tại cuối năm |
| `9M2024` / `6M` / `3M` | lũy kế (`ytd`) | **không hợp lệ** (`transform_outside_language`) | không hợp lệ |
| `TTM@2024-09-30` | `ttm` | không hợp lệ | TTM |
| `2024-09-30` | **không hợp lệ** (không rõ cửa sổ) | cuối quý; ngày giữa quý không hợp lệ | TTM tại ngày |
| `latest` / bỏ trống | kỳ gần nhất tính tới ngày hỏi | | |

### 2.3 Phép so sánh

`change` nhận `yoy` hoặc `qoq`. `change_unit` nhận một trong ba giá trị:

- `pct`: % tăng trưởng, chỉ áp dụng cho chỉ số tiền.
- `pp`: điểm %, chỉ áp dụng cho tỷ lệ. Với tỷ lệ, `pp` là mặc định.
- `vnd`: chênh lệch tiền.

`build_transform` ghép cửa sổ và phép so sánh thành `transform` của thư viện. Ví dụ: `FY` + `yoy` → `ytd_yoy`; quý + `qoq` + `vnd` → `qoq_delta`; tỷ lệ + `yoy` → `yoy_pp`.

Các trường hợp bị từ chối:

- % thay đổi của một tỷ lệ → `custom_arithmetic`.
- `qoq` trên số lũy kế → `transform_outside_language`.
- So sánh trên tỷ số số dư → `transform_outside_language`.

### 2.4 Phân loại câu không biểu đạt được

Lỗi nào chứng tỏ câu nằm ngoài ngôn ngữ đều mang một `category`. Lỗi chỉ do sai hình thức (thiếu trường, sai kiểu) mang `malformed`.

| `category` | Ý nghĩa |
|---|---|
| `metric_outside_catalog` | chỉ số hoặc định nghĩa không có trong danh mục 14 chỉ số |
| `multi_metric` | nhiều chỉ số trong một câu, hoặc phép toán giữa các chỉ số |
| `custom_arithmetic` | phép tính tự do (tỷ trọng, trung bình, tổng nhiều mã, % thay đổi của tỷ lệ…) |
| `period_outside_language` | nhiều kỳ không quy về YoY/QoQ, ngày giữa quý, khoảng tùy ý, nửa năm dạng `2024H1`… |
| `transform_outside_language` | biến đổi không định nghĩa cho chỉ số (lũy kế của số dư, QoQ của lũy kế) |
| `operation_outside_language` | phép ngoài lookup/rank/screen (lọc nhiều điều kiện, xếp hạng hai tiêu chí) |
| `non_data_question` | tư vấn đầu tư, dự báo, giải thích khái niệm |
| `out_of_scope_entity` | đối tượng không nêu được bằng mã hoặc `universe` (vd "các công ty thép") |

`parse_request` vẫn nhận JSON `Query` cũ có trường `transform`, tức JSON mà B0 xuất ra. Nó cũng coi `null` là bỏ trống và chấp nhận `order: "desc"` mặc định ngoài phép rank. Đây là những giá trị LLM hay điền sẵn nhưng không làm đổi nghĩa truy vấn.

## 3. Prompt ([prompt.py](../../src/fin_assistant/method_c/prompt.py))

- Prompt gồm sáu phần: vai trò; bảng danh mục chỉ số **sinh từ `semantic.catalog`** (không chép tay); quy ước đối tượng, kỳ và so sánh; chính sách hỏi lại; danh sách `category`; schema; ví dụ.
- Mọi ví dụ dùng **mã giả lập** `SYN_X`, `SYN_Y`, `SYN_BANK`. Prompt không có câu, số hay đáp án của Dev/Test, không có mã thật, và không có mã `SYN_A`… của bảng Dev; test kiểm tra điều này.
- **Chính sách hỏi lại** khớp quy ước Gold. C chỉ hỏi lại trong bốn trường hợp:
  - "cuối năm" với chỉ số dòng;
  - "tăng bao nhiêu" mà không rõ % hay tiền;
  - ROE không nêu kỳ;
  - "biên lợi nhuận" không rõ gộp hay ròng.

  C **không** hỏi lại về doanh thu ngân hàng, vốn chủ âm hay thiếu dữ liệu, vì bộ thực thi tự xử lý các trường hợp đó.
- User prompt gồm `question_date`, `available_tickers` (lấy từ Snapshot) và câu hỏi.
- Mỗi output C ghi `details.c_prompt = {version, sha256}`. `PROMPT_SHA256` trùng với hash của file prompt chính thức [`configs/prompts/method_c_v1.txt`](../../configs/prompts/method_c_v1.txt). File này là bản sao từng byte của `SYSTEM_PROMPT` (`.gitattributes` chặn đổi xuống dòng); test và `freeze_tv2.py --check` báo lỗi nếu file lệch code.

## 4. Pipeline LLM ([pipeline.py](../../src/fin_assistant/method_c/pipeline.py))

- `MethodC(config, client, store).run_question(...)` và `MethodCPipeline(config, client, facts_df=…, companies_df=…)` cắm thẳng vào `pipelines.phase3_runner` của TV3.
- **Hai chế độ GĐ3.** `max_repair_calls_override=0` là lượt đầu không tự sửa. Giá trị `>0` là tự sửa trong ngân sách của job. Lượt sửa chỉ nhận **thông báo lỗi** của bộ phân tích (loại và nội dung), không nhận giá trị hay đáp án nào.
- **Khi lỗi.** Hết ngân sách thì `output=None`, kèm `error_type` (`json_parse_error` hoặc `c_language_error`, có category trong message). Bản ghi vẫn được ghi để tính vào N; `num_llm_calls` đếm mọi lượt.
- `raw_response` là JSON array chứa transcript các lượt khi có hơn một lượt gọi. Nó có định dạng `protocol.mjs collect` yêu cầu.
- `details` có thêm `c_request`, `c_outcome` (`expressed` / `clarify` / `unsupported:<cat>`), `c_attempts`, `c_versions` và `c_prompt`.
- Có thể chạy offline, không cần LLM: `run_offline(store, request_json, ...)` (dùng cho test và C lý tưởng).

## 5. Bộ chạy truy vấn chẩn đoán (Đề cương 6.5) ([diagnostics.py](../../src/fin_assistant/method_c/diagnostics.py))

Mục tiêu là tách lỗi **hiểu câu** khỏi lỗi **thực thi/dữ liệu**.

**Cách chạy.** Người gán nhãn viết truy vấn chuẩn cho mỗi ca lỗi `DX…`. Bộ chạy bỏ qua lớp hiểu câu (không dùng LLM, không dùng quy tắc B0) và đưa truy vấn chuẩn vào **cùng bộ thực thi, cùng Snapshot**. Nếu sổ có cây số học `gold_query` của TV4, bộ chạy tính cây đó trên cùng dữ liệu, bằng cách duyệt cây chứ không dùng `eval`.

**Định dạng `canonical_query`** (`annotator_to_c`):

- JSON `c-query-1.0` đầy đủ; hoặc
- dạng từ vựng Gold: `{"metric": "net_revenue_yoy", "ticker": "FPT", "period": "FY2024"}`. Tên chỉ số có thể mang hậu tố `_yoy`, `_qoq`, `_yoy_pp`, `_qoq_pp`, `_delta`; riêng `_delta` cần thêm `"change"`; hoặc
- `{"action": "clarify" | "unsupported", ...}`.

**Đọc kết quả** (`records.jsonl`):

| Tình huống | Kết luận |
|---|---|
| Truy vấn chuẩn đúng, hệ thống sai | lỗi **hiểu câu** |
| Truy vấn chuẩn sai, cây khớp Gold | lỗi **công thức / quy tắc / bộ thực thi** |
| Truy vấn chuẩn sai, cây cũng lệch | lỗi **dữ liệu** |
| `conversion.status = not_expressible` | câu **nằm ngoài ngôn ngữ C** (có `category`) |
| `conversion.status = annotation_error` | truy vấn chuẩn viết sai, trả lại người gán nhãn |

Bộ chạy **không đọc Gold và không chấm**. Nó bỏ `expected_result`/`source_cell_ids` khỏi đầu vào và xuất `predictions.jsonl` (Output Contract, `pipeline="C-diag"`, `question_id` = mã `DX…`). TV5 chấm file này bằng Bộ chấm như mọi lượt chạy khác.

```powershell
python scripts/run_diagnostic_queries.py --register runs/phase3/diagnostics/register.json `
    [--canonical canonical.json] --facts <snapshot.csv> [--session-dir runs/phase3/experiment-001] `
    --out runs/phase3/diagnostics/run-001
```

- Khi ca không ghi ngày hỏi, `--session-dir` lấy ngày đó qua `origin_job_id` → `plan.json` → `questions.for-runner.json`.
- Ca `pending_annotation` bị bỏ qua nhưng vẫn được ghi lại.
- Thư mục `--out` đã có dữ liệu thì bộ chạy từ chối, không ghi đè.

## 6. Đóng băng

`python scripts/freeze_tv2.py [--out <thư mục>]` dựng các file sau vào `artifacts/tv2/`. Thư mục này **không commit**; dựng lại luôn cho cùng hash.

- `b0-1.2.zip` và `c-1.0.zip`: gói zip **tất định** (thứ tự file cố định, mốc thời gian 1980-01-01, xuống dòng LF). Mỗi gói chứa bao đóng import tĩnh của `fin_assistant` tính từ điểm vào B0 hoặc C, cùng runner GĐ3, kèm `FREEZE.json` (version, RuleConfig, hash prompt, hash từng file). Gói import được trực tiếp bằng `PYTHONPATH=<zip>`.
- Prompt C **không** nằm trong `artifacts/` mà ở `configs/prompts/method_c_v1.txt` (có commit), để TV3 khóa vào `runs/phase3-config.json`. SHA-256 = `29730ab6151a44f3a030b70fbfb0499ff5949dd4e8bc86815e0acb87c265dbb5`.
- `manifest.json`: có sẵn khối `builds` cho `benchmark/phase3/config.template.json`. Phần `llm` để trống, vì nhóm chốt chung cho cả A, B và C.

`--check` dựng lại gói trong bộ nhớ, so với bản đã ghi, rồi liệt kê file nguồn nào đã đổi.

## 7. Kết quả trên Dev: khả năng biểu đạt

TV2 viết một truy vấn chuẩn cho mỗi câu Dev, **từ câu hỏi chứ không từ đầu ra hệ thống**: [`canonical_queries.json`](../reports/method_c_dev/canonical_queries.json). Các truy vấn này **chưa có người duyệt độc lập**. Chúng được chạy qua bộ chạy chẩn đoán, tức là "C lý tưởng": C khi lớp hiểu câu không có lỗi. Lệnh: `python scripts/run_tv2_dev.py`.

| Kết quả | Số câu | Câu |
|---|---|---|
| Biểu đạt được (`kind=query`) | 54 | các câu còn lại |
| Hỏi lại đúng quy ước (`kind=clarify`) | 3 | D211 ("cuối năm"), D212 (tiền hay %), D213 (ROE không kỳ) |
| **Không biểu đạt được** | **1** | **D203**, `custom_arithmetic`: % thay đổi tương đối của một tỷ lệ (biên LN). Ngôn ngữ chỉ có chênh lệch điểm %. |

| C lý tưởng | N | A | W | Hành vi đúng | Hỏi lại thừa |
|---|---|---|---|---|---|
| truy vấn chuẩn → bộ thực thi C | 58 | 48 | 1 (D204) | 55 | 0 |

Hai câu biểu đạt được nhưng vẫn chưa khớp Gold:

- **D204** biểu đạt được (`gross_margin_yoy_pp`, trả `0.05`). Gold dùng tên `margin_yoy_pp` (không có trong danh mục) và ghi điểm % theo **thang 5**, trong khi các tỷ lệ khác ghi dạng phân số. Đây là ca W duy nhất của C lý tưởng.
- **D217** biểu đạt được (`net_revenue`, `2024Q3`), nhưng dữ liệu không có dòng quý. Đây là giới hạn của hợp đồng dữ liệu, không phải của ngôn ngữ.

**Đối chiếu độc lập.** Với 38 câu số thật, công thức Gold của TV4 được chuyển thành cây số học và tính trên cùng dữ liệu:

- bộ thực thi C **khớp cây 38/38**;
- dữ liệu nạp vào store **khớp bảng nguồn 38/38**.

Như vậy, trên Dev, mọi chênh lệch còn lại nằm ở quy ước hoặc phạm vi, không ở công thức hay dữ liệu.

## 8. Giới hạn đã biết và việc cần nhóm xử lý

- Chỉ một chỉ số mỗi câu. Không có phép số học tự do. Không lọc nhiều điều kiện. Không có kỳ tùy ý (xem 2.4).
- Quy đổi lũy kế thành quý là việc của ETL TV1 (đặc tả T6), không thuộc ngôn ngữ C. Nếu Snapshot thiếu dòng quý, C trả `missing_data` chứ không tự trừ lũy kế (Dev D217).
- Client `OpenAICompatibleClient` của TV3 ép `response_format` = `pilot_response_schema` khi gọi ollama cục bộ. Schema đó không phải `c-query-1.0`, nên khi chạy C (và cả A/B) với ollama cần tắt ép schema hoặc truyền schema của từng phương pháp.
- **Chưa chạy C với LLM thật.** `configs/llm.*.json` vẫn là mock/TBD. Khi có cấu hình chốt: `python scripts/run_tv2_dev.py --c-config <cfg> [--repair 3] --seed 11`.
- **TV4/TV5:** thống nhất thang điểm % trong Gold (đề nghị phân số `0.05`, hoặc bộ chấm quy đổi theo `unit="pp"`). Quyết thêm: câu "biên lợi nhuận" chung chung có tên chỉ số riêng hay phải hỏi lại (D204).
- **TV1:** Snapshot cần có dòng quý suy ra từ lũy kế (D217, đặc tả T6).
- **TV4:** duyệt độc lập `canonical_queries.json` trước khi dùng làm tham chiếu chính thức.
