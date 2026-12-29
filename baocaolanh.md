# Báo cáo công việc cá nhân — Lanh (TV3)

- **Dự án** — Trợ lý hỏi đáp tiếng Việt trên dữ liệu báo cáo tài chính VN30
- **Phạm vi** — Giai đoạn 1–4, từ khung tích hợp ban đầu đến verifier C2.2 và runner phiên mù
- **Mốc báo cáo** — 29/12/2026, bằng chứng trên `main` đến `3cf37d2`, mã chạy C2.2 tại `f112091`
- **Vai trò** — LLM pipeline, thực thi cô lập, thử nghiệm, demo và bàn giao bằng chứng tái lập

## 1. Tóm tắt kết quả

TV3 xây dựng luồng từ câu hỏi tiếng Việt đến đầu ra có thể chấm và truy vết. Công việc gồm hợp đồng đầu ra, adapter B0, sandbox, phương pháp A/B, tích hợp ngôn ngữ C, runner đánh giá nhiều hệ thống, nguyên mẫu C2.2, các vòng sửa parser/verifier và demo M5. TV1 phụ trách dữ liệu, TV2 phụ trách lớp ngữ nghĩa và B0, TV4 giữ câu hỏi/Gold và điều phối phiên mù, TV5 kiểm toán và chấm độc lập. Việc tích hợp dùng chung các thành phần này nên kết quả hệ thống là kết quả phối hợp. [Kế hoạch và phân công](kehoach.md)

Tại `f112091`, hai lượt Qwen2.5 7B trên Dev-27 gốc cùng đạt **21/27 đúng hành vi, 17/23 đúng số, 0 sai âm thầm**. Bộ diễn đạt lại D đạt **19/27, 15/23, 2 sai âm thầm**, giảm đúng hai câu đúng hành vi so với Dev gốc. Dev-38 `pdf-candidate` đạt **33/38**, có 5 sai âm thầm theo Gold lịch sử và 0 lỗi thực thi. Các điểm tại `f112091` là chấm cục bộ, chờ TV5 tái lập. Ở mốc `f7a601c`, TV5 đã xác nhận độc lập điểm 21/27 trên Dev gốc và 16/27 trên bộ C. Đối chứng C2.1 trên Dev gốc đạt 11/27 đúng hành vi, 7/23 đúng số và 13 sai âm thầm. [Biên bản cổng Dev](docs/qa/phase4-dev-gate-handoff-20261227.md) · [Chấm độc lập bộ C](docs/qa/tv5-gd4-dev-c-va-roe-period-decision-20261228.md)

Mốc `f112091` đạt **991 test, 0 bỏ qua**, gồm **2/2 test với ZIP B0 đã khóa**. Cả **81/81 lượt kiểm kế hoạch chuẩn** qua parser, verifier và executor trên câu gốc, B và C. Bộ D đã chạy xong, kết quả chạm ngưỡng giảm tối đa của cổng diễn đạt lại. Phiên mù 36 câu vẫn chờ đối chiếu độc lập và quyết định khóa của nhóm. [Phiếu xác nhận TV2](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md#6-xác-nhận-trên-f112091-29122026) · [Bàn giao bộ D](artifacts/phase4/tv5-log-handoff.md#c22-bộ-d-tại-f112091)

## 2. Công việc đã thực hiện

### 2.1. GĐ1 — Hợp đồng đầu ra, Pilot và hạ tầng LLM

| Đầu việc | Cách triển khai và kết quả |
| --- | --- |
| Cấu hình và client LLM | Xây `LLMConfig` và factory dùng chung, hỗ trợ mock xác định, OpenAI-compatible, Gemini và về sau Ollama. Cố định thông số theo cấu hình, truyền khóa qua môi trường, lưu metadata và transcript JSONL. Pilot mock 5 ví dụ × 3 lần cho **15/15** đầu ra hợp lệ. |
| Output Contract | Cùng TV2/TV5 thống nhất sáu trạng thái nghiệp vụ, khóa dòng `(ticker, period)`, đơn vị `VND`, `ratio`, `pp`, `times` và metadata cảnh báo. Kiểm tính nhất quán của trạng thái, giá trị, dòng bảng và ứng viên làm rõ. Lỗi parse/thực thi vẫn có bản ghi để bộ chấm tính đủ mẫu số. |
| Adapter nguồn và bộ chấm | Chuyển `B0Answer`, kết quả đơn/bảng và ca cần hỏi lại sang `PipelineOutput`. Chuẩn hóa kỳ, ứng viên chỉ tiêu ngân hàng, đơn vị và kỳ trong cảnh báo. Pilot B0 có **30/30** bản ghi đạt contract và **15/30** đúng hành vi. Trong 19 câu được trả lời có 6 sai âm thầm. Bốn fixture đánh tráo mã/kỳ, che lỗi bằng cảnh báo và luôn hỏi lại đều bị bộ chấm trừ điểm. |
| Sandbox ban đầu | Dùng AST, tiến trình Python cô lập, môi trường tối giản, thư mục đọc được chỉ định và giới hạn tài nguyên/thời gian. Đây là nền để chạy mã Pandas do mô hình sinh. |

[Báo cáo GĐ1](docs/reports/lanh_giai_doan_1.md) · [Output Contract](docs/specs/output-contract.md) · [Runner](src/fin_assistant/pipelines/runner.py) · [Adapter](src/fin_assistant/pipelines/adapters.py)

### 2.2. GĐ2 — Bảng wide, A/B và sandbox v1.0

- **Phương pháp A:** chuyển facts dạng long thành bảng wide theo mã, kỳ, phạm vi hợp nhất và thời điểm hỏi. Áp dụng `as_of_date <= question_date`, chọn phiên bản công bố phù hợp và giữ tham chiếu nguồn. Prompt mô tả schema và công thức, LLM sinh Pandas trên `df`. Cách này có độ linh hoạt cao nhưng giao cho mô hình việc chọn dữ liệu, phép tính và nhãn đầu ra. [Bảng wide](src/fin_assistant/pipelines/wide_table.py) · [A/B/C pipeline](src/fin_assistant/pipelines/methods.py)
- **Phương pháp B:** vẫn sinh Python, bổ sung API chỉ đọc của lớp ngữ nghĩa như `get_metric`, `get_metric_multi`, `rank`, `screen`. Sau đó chuẩn hóa `MetricResult`/kết quả bảng trước khi chấm. A và B dùng chung cơ chế một lượt hoặc tự sửa có ngân sách. Adapter chuyển được **58/58** câu Dev GĐ2 theo báo cáo triển khai. [Báo cáo GĐ2](docs/reports/lanh_giai_doan_2.md)
- **Sandbox v1.0:** bổ sung kiểm AST, kiểm quyền ở runtime, hạn chế truy cập mạng/tệp/tiến trình, timeout và test hồi quy. Sửa `TV5-SEC-01` sau rà soát độc lập và `TV5-REG-02` để các thao tác Pandas hợp lệ tiếp tục chạy qua khác biệt Python/Pandas. Phạm vi xác nhận là các trường hợp đã kiểm và môi trường đã thử. [Sandbox](src/fin_assistant/pipelines/sandbox.py) · [Test TV5](tests/pipelines/test_sandbox_tv5_security.py) · [Báo cáo GĐ2](docs/reports/lanh_giai_doan_2.md)

### 2.3. GĐ3 — Sáu hệ thống, runner niêm phong và chính sách chấm

- **Snapshot v1.0 và C1:** tiếp nhận bảng wide chính thức, thêm trường lưu chuyển tiền tệ và chuẩn hóa cột/kỳ. Tích hợp `Query.json_schema()` và bộ thực thi C của TV2, xuất chung Output Contract. Trên máy Ollama, sửa cách truyền structured output theo phương pháp, thiết lập ngữ cảnh 8.192 token qua `/api/chat` và xử lý đầu ra thiếu trạng thái. [Báo cáo GĐ3](docs/reports/lanh_giai_doan_3.md) · [Client](src/fin_assistant/pipelines/llm_client.py)
- **Hai thí nghiệm phụ:** B1 đưa CSV thô vào prompt và dừng có mã lỗi nếu vượt context. D sinh SQL đọc DuckDB/SQLite, chỉ nhận một truy vấn đọc và vẫn kiểm contract ở đầu ra. Ở lần nhận gói TV1 v3.0, B1 đọc **9.801 dòng**, dự toán **401.149 token** so với 8.192 và dừng trước khi gọi mô hình. D chạy đúng hai truy vấn SQL kiểm tra cố định trên **10.429 facts và 26 công ty**. Ở ca sinh SQL bằng 7B, lượt đầu bị trình kiểm SQL chặn và sau hai lượt sửa đầu ra vẫn thiếu `metric`. B1 và D có bằng chứng tích hợp giao diện, đã được cắt khỏi ma trận Test mù GĐ3. [Đối chiếu gói B1/D](docs/data/tv1_data_definition_and_rebuild.md#61-kết-quả-kiểm-gói-b1d-v30-của-tv3) · [Báo cáo tiến độ nhóm](docs/reports/tien-do-20261215/bao-cao-tien-do-gui-giang-vien.md)
- **Runner và đóng băng:** chuẩn hóa `B0/A/B/C/B1/D` qua lịch chạy, file câu hỏi dành riêng cho runner, manifest prompt/build và bản ghi thu thập. Runner Test mù GĐ3 đọc lịch và câu hỏi, Gold do phía chấm giữ. Đóng gói runner Docker, kiểm chéo Python–Node và ghi đủ transcript khi tự sửa. Mốc triển khai GĐ3 ghi **48/48 test pipeline** và **6/6 test giao thức Node**. [Runner GĐ3](src/fin_assistant/pipelines/phase3_runner.py) · [Đóng băng build](scripts/freeze_phase3_builds.py) · [Báo cáo GĐ3](docs/reports/lanh_giai_doan_3.md)
- **Chính sách chấm v1.2:** TV3 dùng fixture giả lập để kiểm độ tương thích giữa Output Contract và scorer, đối chiếu nhãn A/B, quy đổi tỷ lệ, trạng thái ngoài phạm vi và hai ứng viên làm rõ ROE. Nhóm ký chung chính sách, dùng lại log gốc khi chấm. Phần xác nhận Gold và ký chấm độc lập do TV4/TV5 đảm nhiệm. [Rà contract và scorer](docs/qa/phase3-tv3-contract-review-20261213.md) · [Đề xuất v1.2](docs/qa/phase3-tv3-scoring-policy-proposal-20261213.md)

**Kết quả Test mù GĐ3 của nhóm.** Ma trận 42 câu ghép cho **798 lượt** gồm B0 và A/B/C trên ba seed, với chế độ một lượt và tự sửa cho mô hình. Theo bảng chính thức v1.2, tỷ lệ đáp án đúng `(A−W)/N` của tất cả hệ thống là **0%**. A sau sửa tăng tỷ lệ trả lời từ **23,8% lên 95,2%**, toàn bộ đáp án đã trả lời vẫn sai. C sau sửa trả lời **18/126 lượt**, 18 lượt đều sai và 108 lượt còn lại báo ngoài phạm vi. Tỷ lệ sai âm thầm thấp hơn A trong phép thử này đi kèm độ phủ thấp. Rà độc lập 14 ca số học thấy **14/14** công thức khớp Gold trên ô đã niêm phong, trong khi Snapshot v1.0 chỉ khớp **6/14**, lệch 7 và thiếu 1. C1 đồng thời thiếu khả năng biểu đạt cả 14 công thức. Hai vấn đề dữ liệu và ngôn ngữ truy vấn cần được xét riêng. [Bảng điểm và chẩn đoán nhóm](docs/reports/tien-do-20261215/bao-cao-tien-do-gui-giang-vien.md#5-kết-quả-thực-nghiệm-gđ3-chẩn-đoán-lỗi--giới-hạn-công-bố)

### 2.4. GĐ4 — C2.2, kiểm tra kế hoạch và phân tích lỗi

A/B được giữ làm đối chứng. Trên Dev-38 của GĐ3, A đạt **0/38** với 38 sai âm thầm, B đạt **2/38** với 25 sai âm thầm và 9 lỗi thực thi. TV3 phân loại lỗi B thành dùng sai phép biến đổi, sai định dạng kỳ, đọc sai kiểu kết quả API và thiếu trường xuất. A thường sửa được mã chạy nhưng chọn sai dòng, kỳ hoặc công thức. Chẩn đoán này dẫn tới việc ưu tiên kiểm ý định tài chính trước thực thi ở C2.2. [Phân nhóm lỗi A/B](docs/qa/phase4-tv3-ab-error-taxonomy-20261218.md)

| Thành phần | Cách triển khai |
| --- | --- |
| Phân rã và kế hoạch | LLM xuất JSON có phần mô tả ý định và kế hoạch gồm bước tra cứu, phép tính, phụ thuộc và bước đầu ra. Parser kiểm schema, đồ thị, toán hạng và nhãn kỳ. Phép tính nhiều bước như cộng/trừ/chia, bình quân, tăng trưởng và chênh lệch điểm phần trăm dùng bộ toán tử định sẵn. |
| Kiểm trước thực thi | Verifier đối chiếu kế hoạch với câu hỏi tiếng Việt về mã, kỳ, cửa sổ lũy kế, thứ tự phép chia/trừ, phạm vi ROE, cơ sở mẫu số, đơn vị và việc dùng LNST hay số dư NCI. Tách lỗi chắc chắn phải chặn khỏi tín hiệu mềm có thể nhắc một lần trong `repair`. |
| Thực thi có truy vết | Executor tra `FactStore` theo ngày hỏi, chạy phép tính theo thứ tự phụ thuộc và gom trace, input refs, warning. Dùng lớp ngữ nghĩa và kết quả tính từ dữ liệu của snapshot. Khi người dùng yêu cầu ROE/ROA theo số cuối năm, kế hoạch phải biểu diễn đúng cơ sở mẫu số thay vì dùng tỷ lệ danh mục tính theo bình quân. |
| Tự sửa có ngân sách | Phản hồi lỗi parser/verifier theo bước cụ thể. Giữ JSON trước ở lượt sửa phù hợp để mô hình chỉ sửa cấu phần sai. Khi lặp lỗi, cho lập lại kế hoạch. Giữ kỳ hợp lệ trong từng toán hạng và tránh đoán lại kỳ đầu ra khi mô hình đưa cả khoảng năm. |
| Thử nghiệm và bàn giao | Runner Dev hỗ trợ ZIP đầu vào, câu kiểm giả lập, `first_pass` và `repair`, xuất output, transcript, trace, thời gian/token và tóm tắt. Kèm commit, hash cấu hình/dữ liệu/log và runtime cho TV5 chấm độc lập. Kết quả `first_pass` suy ra từ log `repair` được gắn nhãn riêng. |

[Đặc tả Sub-query Plan](docs/specs/c22-subquery-plan-spec.md) · [Parser](src/fin_assistant/c22/schema.py) · [Pipeline](src/fin_assistant/c22/pipeline.py) · [Executor](src/fin_assistant/c22/executor.py) · [Verifier](src/fin_assistant/c22/verifier.py) · [Runner Dev](scripts/run_phase4_c22_eval.py)

**Ví dụ nghiệp vụ trong kế hoạch.** LNST cổ đông không kiểm soát được tính bằng LNST hợp nhất trừ LNST cổ đông mẹ, còn `nci` là số dư lợi ích cổ đông không kiểm soát trên bảng cân đối. Khi tính ROE mẹ có thể lấy vốn mẹ trực tiếp hoặc suy từ vốn hợp nhất trừ NCI. Tỷ lệ ROE/ROA trung gian mang `ratio`, thương của hai tỷ lệ có thể mang `times` nếu câu hỏi yêu cầu số lần. Chênh lệch hai tỷ lệ có thể mang `pp`. Bộ kiểm phải phân biệt phép chia cho số dư cuối năm và phép chia cho bình quân hai mốc, cũng như thứ tự tử số/mẫu số. Executor còn kiểm mẫu số vốn chủ không dương và truyền cảnh báo cùng ô dữ liệu liên quan. Các ràng buộc này biến một JSON hợp lệ về cú pháp thành một kế hoạch kiểm được về nghiệp vụ. [Quy ước kỳ, đơn vị và cảnh báo](docs/specs/c22-subquery-plan-spec.md#2-quy-ước-kỳ-đơn-vị-và-lan-truyền-lỗi)

**Các vòng triển khai.** `cb6a78a` dựng prototype, runner và demo. `5ca1c90` bổ sung vốn hợp nhất/NCI, đơn vị số lần, hành vi thiếu dữ liệu ngân hàng và test 27 kế hoạch chuẩn. `6bfc285`, `3bad72a` và `7d8f976` chuẩn hóa kỳ, tăng kiểm tra tài chính và hướng dẫn tự sửa. Cúc đồng phát triển executor, các guards và bản C2.1 đối chứng. Ở `6e41af0`, TV3 thay ví dụ dễ trùng Dev bằng ví dụ giả lập, dùng verifier hai mức và tăng context từ 6.144 lên 8.192. `2f13aac`, `39f264d` và `cb7b3a3` siết chiều tính LNST, đối chiếu phạm vi ROE và nhận biến thể tiếng Việt. `f7a601c` bảo toàn ý định kỳ qua lượt sửa. Các vòng hội tụ dần trên Dev, vì vậy các tập diễn đạt đã dùng để sửa lỗi phải được coi là tập đã lộ. [Nhật ký thí nghiệm và các phiên bản](docs/qa/phase4-tv3-dev-experiments-20261220.md) · [Kế hoạch vòng 2](docs/qa/ke-hoach-vong-2-gd4-20261221.md)

**Sau bộ C.** `72c7426` sửa định dạng và ý định ở ba nhóm câu. D405 được nhắc dùng kỳ cuối khi trường kết quả ghi hai năm. D410/D416 chỉ bỏ bước placeholder nếu không có tham chiếu hợp lệ đến nó. D425 bổ sung metric hỏi lại khi có đúng hai lựa chọn ROE. Phát lại với JSON D405 đã sửa kỳ cho số đúng, qua đó định vị lỗi ở parser/kế hoạch. `21bb369` nhận thêm cách nói số dư chốt năm, thứ tự trong “ROE A gấp ROE B mấy lần” hoặc “A chia B”, và phân biệt cụm nói rõ phạm vi LNST với yêu cầu tính LNST cổ đông không kiểm soát. Ca D415 bộ C trước đó lọt verifier dù dùng ROE và ROA bình quân. Phát lại sau sửa chặn cả hai bước sai, đồng thời giữ kế hoạch chuẩn. TV3 thêm 10 ca kiểm hồi quy. [Bàn giao kỹ thuật](docs/qa/phase4-dev-gate-handoff-20261227.md#rà-ngoại-tuyến-sau-bộ-c) · [Phiếu rà của Cúc](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md) · [Commit verifier](https://github.com/dlxik/NLP-AI-financial-data-assistant/commit/21bb3694aaea1a06d86a9841de1786855a7e702d)

**Rà bản cuối với TV2.** Khi phát lại 254 lượt đã lưu mà parser đọc được tại vòng `21bb369`, thay đổi quan sát được là chặn kế hoạch sai D415 bộ C. Sau đó Cúc phát hiện lỗi mới ở “Chia ROE A cho ROE B”. Quy tắc cũ coi ROE ngay sau “chia” là mẫu số, nên có thể chặn kế hoạch đúng và nhận kế hoạch đảo. Cúc sửa ở `f112091`. Lanh duyệt các dạng câu đặt “chia” ở đầu hoặc giữa, xác nhận kế hoạch đảo bị chặn, kiểm lại 81 kế hoạch chuẩn và gộp lên `main`. Probe độc lập của TV2 còn ghi 1 ca chặn nhầm và 3 ca bỏ lọt trên 32 cách hỏi do TV2 soạn, nên kết quả kiểm hồi quy chỉ áp dụng cho các ca đã thử. [Xác nhận của TV2](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md#6-xác-nhận-trên-f112091-29122026)

### 2.5. Demo M5 và tích hợp runner phiên mù GĐ4

- **M5:** giao diện Streamlit trình bày câu hỏi, kết quả, bước tính, cảnh báo và ô nguồn. Khi có CSV đối chiếu của TV1/TV5, nối vị trí PDF bằng mã báo cáo, mã tham chiếu nguồn, ticker, giá trị và đơn vị. Ô chưa có locator vẫn hiển thị mã nguồn. Xuất JSON tái lập kèm câu hỏi, phương pháp, kế hoạch offline nếu có, hash snapshot/cấu hình và trace. Có chế độ chạy minh họa bằng dữ liệu và kế hoạch giả lập để trình bày luồng mà không cần gọi mô hình. [Demo](scripts/demo_m5_app.py) · [Dịch vụ và locator](src/fin_assistant/c22/demo_service.py) · [Script tái lập](scripts/run_phase4_reproduce.py) · [Test demo](tests/c22/test_c22_demo_and_eval.py)
- **Runner phiên mù:** Cúc xây `b0_frozen.py` và nhánh `--b0-zip`. TV3 rà, tích hợp tại `ee768bf` và chạy `draft → live → verify` với 36 câu giả lập, ZIP thử nghiệm và mock LLM. Kết quả có **252 lượt**, gồm 36 đầu ra B0 từ tiến trình riêng. Runner kiểm SHA-256 của B0 và đưa vào manifest khóa. Bản sửa `384d3cd` chuyển từ `-I` sang `-E -P` trên Python 3.11 trở lên, dùng `-E` trên 3.10, để nạp được thư viện cài theo người dùng. TV3 kiểm ZIP B0 chính thức tại `f112091`: **2/2 test** đạt và **81/81 đầu ra** trùng giữa cờ cũ và mới khi bỏ thời gian đo, đều qua Output Contract. Kiểm gói B0 thật và phiên mô phỏng đã hoàn tất. Phiên mù thật còn chờ hồ sơ khóa. [Runner](scripts/tv4_blind.py) · [B0 cô lập](scripts/b0_frozen.py) · [Quy trình phiên mù](docs/qa/tv4-gd4-chay-mu.md)

## 3. Bảng điểm GĐ4 và cách đọc

**Đúng hành vi** tính trên toàn tập và bao gồm các trạng thái thích hợp như hỏi lại hoặc báo thiếu dữ liệu nếu Gold yêu cầu. **Đúng số** tính trên các câu có Gold là kết quả số, xét giá trị trong dung sai và các trường bắt buộc như kỳ/đơn vị. **Sai âm thầm** là lượt đã xuất đáp án nhưng bị chấm sai, khác với lỗi parser, verifier hoặc thực thi. Vì vậy 0 sai âm thầm có thể đi cùng nhiều lỗi thực thi. `First_pass` suy ra dùng lần sinh đầu đã lưu theo giao thức chấm, không phải một phiên độc lập. [Chính sách chấm GĐ4](docs/qa/tv5-gd4-scoring-policy-candidate.md) · [Mã bộ chấm](scripts/score_phase4.py)

### 3.1. Dev-27 gốc và các bộ diễn đạt lại

Dev-27 có ba câu mỗi họ, gồm cầu nối biến động vốn mẹ, tỷ trọng lợi nhuận theo sở hữu, nguồn tài trợ tài sản, đóng góp NCI vào biến động lợi nhuận, so sánh ROE/ROA, chênh gia tốc tăng trưởng lợi nhuận, phần dư đối chiếu vốn–lợi nhuận, đóng góp vào tăng trưởng nguồn vốn và xung đột phạm vi sở hữu. Gold có **23 câu số, 2 câu thiếu dữ liệu và 2 câu cần làm rõ**. Các bộ diễn đạt giữ mục tiêu tài chính, nhờ đó mức rơi điểm phản ánh độ nhạy với cách hỏi trong cùng họ. [Thiết kế Dev-27](benchmark/dev/phase4/tasks.csv) · [Xác nhận đối chiếu các bộ](docs/qa/phase4-dev-gate-handoff-20261227.md)

| Tập / mốc | Hệ thống, chế độ | Đúng hành vi | Đúng số | Sai âm thầm | Lỗi thực thi, khi có |
| --- | --- | ---: | ---: | ---: | ---: |
| Dev-27 gốc, v0.7.1 | 7B C2.2 repair | 18/27 | 14/23 | 5/27 | 4 |
| Dev-27 gốc, v0.8 r1 `6e41af0` | 7B C2.2 repair | 20/27 | 16/23 | 3/27 | 4 |
| Bộ B, v0.8 r1 `6e41af0` | 7B C2.2 repair | 9/27 | 8/23 | 9/27 | 7 |
| Bộ B, `39f264d` | 7B C2.2 repair | 13/27 | 10/23 | 7/27 | 7 |
| Bộ B, đối chứng | 7B C2.1 repair | 11/27 | 9/23 | 8/27 | 7 |
| Dev-27 gốc, đối chứng | 7B C2.1 repair | 11/27 | 7/23 | 13/27 | 2 |
| Dev-27 gốc, `f7a601c`, mỗi lượt trong hai lượt | 7B C2.2 repair | **21/27** | **17/23** | **0/27** | 6 |
| Dev-27 gốc, `f7a601c`, mỗi lượt | 7B C2.2 first_pass suy ra | 13/27 | 10/23 | 0/27 | — |
| Bộ C, `f7a601c` | 7B C2.2 repair | **16/27** | **14/23** | **2/27** | 9 |
| Bộ C, `f7a601c` | 7B C2.2 first_pass suy ra | 12/27 | 10/23 | 2/27 | — |
| Dev-27 gốc, `f112091`, mỗi lượt trong hai lượt | 7B C2.2 repair | **21/27** | **17/23** | **0/27** | 6 |
| Dev-27 gốc, `f112091`, mỗi lượt | 7B C2.2 first_pass suy ra | 13/27 | 10/23 | 0/27 | — |
| Bộ D, `f112091` | 7B C2.2 repair | **19/27** | **15/23** | **2/27** | 6 |
| Bộ D, `f112091` | 7B C2.2 first_pass suy ra | 16/27 | 13/23 | 1/27 | — |
| Dev-27 gốc, đối chứng TV2 trên `main` | B0 | 2/27 | 2/23 | 9/27 | — |
| Bộ B, đối chứng TV2 | B0 đóng băng | 1/27 | 1/23 | 8/27 | — |
| Bộ C, đối chứng TV2 | B0 đóng băng | 1/27 | 1/23 | 8/27 | — |
| Bộ D, TV5 chấm lại log TV2 | B0 đóng băng | 3/27 | 3/23 | 7/27 | — |

Bảng dùng điểm theo quy tắc `accepted_periods` của Dev-27 khi có hai cách chấm. Chấm nghiêm ngặt, v0.8 r1 đạt **19/27** trên gốc và **7/27** trên B. Bản B0 của `main` do Hiền chạy đạt **2/27** trên B và **1/27** trên C. Chênh ở B do một ca hỏi lại có ghi ngữ cảnh khác bản đóng băng. Nếu cấu hình phiên mù chọn B0 đóng băng, lấy đúng số của bản đóng băng làm đối chứng. [Nhật ký Dev-27](docs/qa/phase4-tv3-dev-experiments-20261220.md#11-kết-quả-c22-v08-lượt-1-với-qwen257b-trên-đủ-27-câu-dev-26122026) · [Bàn giao cổng Dev](docs/qa/phase4-dev-gate-handoff-20261227.md) · [Đối chứng B0 đóng băng](docs/qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md)

**Chi phí và độ lặp.** Hai lượt gốc `f7a601c` đều dùng 51 lượt gọi, tức khoảng 1,89 lượt/câu, và quyết định chấm từng câu trùng byte. Bộ C cũng dùng 51 lượt gọi. Ở đối chứng r1 ghi trong log, C2.2 mất khoảng **161 giây/câu** trên gốc và **185 giây/câu** trên B, còn C2.1 lần lượt khoảng **13** và **18 giây/câu**. Đây là thời gian của các bản/cấu hình đã ghi trên máy chạy, cần lưu cùng metadata khi trích. Ở lượt r2 `2f13aac`, Lanh đạt **21/27**, Hiền **17/27** trên cùng câu và Gold. Probe D414/D418 với yêu cầu giống từng byte vẫn cho phản hồi đầu khác. Hai máy khác phiên bản Ollama (`0.5.7` và `0.40.26`) và trạng thái VRAM được ghi. Chưa cô lập tác động từng biến, nên dùng hai lượt cùng máy để mô tả độ lặp trong cấu hình cụ thể. [Nhật ký đối chứng và runtime](docs/qa/phase4-tv3-dev-experiments-20261220.md) · [Chấm độc lập r2](docs/qa/tv5-gd4-r2-independent-check-20261226.md)

**Tác động của repair.** Tại `f112091`, hai lượt gốc tăng từ **13 lên 21** đúng hành vi khi so với `first_pass` suy ra. Bộ D tăng từ **16 lên 19**, đúng số từ 13 lên 15 và sai âm thầm từ 1 lên 2. So với mỗi lượt gốc, bộ D giảm 2 câu đúng hành vi và 2 câu đúng số. Cả hai lượt gốc có 51 lượt gọi và quyết định chấm từng câu trùng byte. Bộ D có 44 lượt gọi, chạy khoảng 100 phút, gần bằng lượt gốc thứ hai dù gọi ít hơn. Các lượt này dùng Ollama 0.5.7, Qwen2.5 7B Q4_K_M, seed 11, context 8.192, timeout 600 giây và tối đa ba lượt gọi mỗi câu. [Bàn giao cổng Dev](docs/qa/phase4-dev-gate-handoff-20261227.md) · [Gói bộ D](artifacts/phase4/tv5-log-handoff.md#c22-bộ-d-tại-f112091)

**Hai sai âm thầm còn lại trên bộ D.** D403 tính chênh lệch tỷ trọng theo chiều ngược, cho khoảng +3,30 điểm phần trăm trong khi Gold là −3,30. D415 lập hai tỷ lệ từ cùng cặp LNST mẹ và tổng tài sản rồi chia ra 1,0 lần, trong khi Gold khoảng 1,3006 lần. Lỗi D415 này khác với kế hoạch dùng mẫu số bình quân của bộ C đã bị chặn khi phát lại. Sáu lỗi thực thi trên D gồm bốn lỗi verifier và hai lỗi ngôn ngữ truy vấn. [Trace và quyết định chấm bộ D](artifacts/phase4/dev27-paraphrase-d-f112091-lanh.zip)

**Đối chứng B0 trên D.** TV5 chấm lại log Cúc và xác nhận 3/27 đúng hành vi, 3/23 đúng số, 7 sai âm thầm. Hash byte của câu hỏi trong ZIP D mà TV3 chạy khớp hash đầu vào B0 đã ghi. Trường hash lồng trong manifest còn lệch, chờ TV4 giải thích và TV5 xác nhận gói trước khi coi đây là đối chứng đã khóa. [Phiếu chấm B0 của TV5](docs/qa/tv5-b0-d-dev38-independent-20261229.md)

### 3.2. Dev-38 và chính sách kỳ ROE

| Nguồn / quy tắc | Hệ thống | Đúng hành vi | Sai âm thầm | Ghi chú |
| --- | --- | ---: | ---: | --- |
| Snapshot v2.0 đối chiếu với Gold cũ | B0 | 24/38 | 14/38 | 14 câu trùng nhóm lệch nguồn/phiên bản đã rà. |
| `legacy` khớp Gold cũ | B0 | 38/38 | 0/38 | B0 đã được tinh chỉnh trên tập này. |
| `legacy`, C2.2 v0.7, 3B repair | C2.2 | 27/38 | 4/38 | Mốc trên nguồn cố định, hữu ích khi so các bản 3B dùng `legacy`. |
| `pdf-candidate`, mốc B0 theo nguồn phù hợp | B0 | 38/38 | 0/38 | Đối chứng mạnh trên các câu tra cứu/tỷ lệ đã quen. |
| `pdf-candidate`, Gold lịch sử, `099e726` | 7B C2.1 repair | 12/38 | 13/38 | 13 lỗi thực thi. |
| `pdf-candidate`, Gold lịch sử, `099e726` | 7B C2.2 repair | 33/38 | 5/38 | 0 lỗi thực thi. |
| `pdf-candidate`, Gold lịch sử, `39f264d` và `f7a601c` | 7B C2.2 repair | 32/38 | 5/38 | Mỗi mốc có 1 lỗi thực thi ở D2R10. |
| `pdf-candidate`, Gold lịch sử, `f112091` | 7B C2.2 repair | 33/38 | 5/38 | 0 lỗi thực thi, 50 lượt gọi. `First_pass` suy ra đúng 24/38, 5 sai âm thầm. |
| `pdf-candidate`, Gold điều kiện, `099e726` / `39f264d` | 7B C2.2 repair | 38/38 và 37/38 | 0/38 | Phân tích độ nhạy sau khi xem kết quả. |

TV5 chấp thuận `FY2024` và `TTM@2024-12-31` cho đúng năm ID **D2R01, D2R03, D2R05, D2R07, D2R09**. Cùng là LNST mẹ cả năm chia vốn mẹ bình quân ở hai mốc cuối năm, khớp dữ liệu và công thức. Bảng chính giữ điểm lịch sử vì quyết định được đưa ra sau lượt chạy. Cần đăng ký hai nhãn trước lần chấm mới và áp dụng đồng nhất cho mọi hệ thống. Mức B0 24/38 khi dữ liệu lệch Gold cũng cần giữ đúng ngữ cảnh, vì có thể đánh giá sai vai trò của verifier nếu quy cả 14 ca về lỗi phương pháp. [Rà nguồn và đối chiếu B0](docs/qa/doi-chieu-bai-bao-20261221.md#21-b0-và-c22-trên-38-câu-dev-cũ) · [Quyết định kỳ của TV5](docs/qa/tv5-gd4-dev-c-va-roe-period-decision-20261228.md)

### 3.3. Tín hiệu từ các vòng nhỏ và điều kiện khóa

- Ở v0.7.1, 7B repair đạt **8/9** trên mẫu một câu mỗi họ, nhưng **18/27** trên đủ Dev-27. Vì phần mẫu khó hơn còn lại chỉ đạt 10/18, báo cáo chính dùng cả 27 câu. Một số lượt 3B trên đủ Dev-27 cho 6–7/27 repair, tùy bản. Nhiều biến đi cùng nhau qua các vòng phát triển, nên 3B/7B chủ yếu dùng để chọn cấu hình thí nghiệm. Cấu hình 27B là mẫu thử, workspace chưa có kết quả 27B đã kiểm để báo điểm. [Nhật ký thử nghiệm](docs/qa/phase4-tv3-dev-experiments-20261220.md) · [Cấu hình 27B mẫu](configs/llm.phase4.27b.example.json)
- Cổng yêu cầu hai lượt Dev gốc cùng đạt ít nhất **19/27 đúng**, tối đa **2/27 sai âm thầm**, đúng số tốt hơn C2.1, kiểm Dev-38 và giảm không quá ngưỡng trên bộ diễn đạt chưa dùng. Bộ C tại `f7a601c` mất 5 câu đúng hành vi và đã được dùng để phân tích lỗi. Theo chấm cục bộ trên `f112091`, hai lượt gốc đạt ngưỡng và bộ D giảm đúng 2 câu. So sánh C và D hữu ích để theo dõi kết quả qua các vòng. Vì cả bộ diễn đạt lẫn phiên bản code đều thay đổi, chênh 16/27 → 19/27 chưa đo riêng tác dụng của bản vá. [Điều kiện cổng](docs/qa/ke-hoach-vong-2-gd4-20261221.md#7-quyết-định-sau-khi-chạy-dev)
- **Việc còn chờ:** TV5 chấm độc lập hai lượt gốc, bộ D và Dev-38 trên `f112091`. TV4 cần giải thích trường hash lồng trong manifest D. Sau đó nhóm mới quyết định khóa với Gold, scorer và nguồn đã xác nhận. Chưa có kết quả phiên mù 36 câu hoặc phép thử ngoài chín họ đã thiết kế. [Biên bản hiện tại](docs/qa/phase4-dev-gate-handoff-20261227.md#điều-kiện-quyết-định)

## 4. Đối chiếu với công trình liên quan

| Nguồn | Đối chiếu trực tiếp với phần việc TV3 | Nhận định và giới hạn |
| --- | --- | --- |
| **Program of Thoughts**, Chen và cộng sự | A/B giao phép tính cho Python. C2.2 đi tiếp theo hướng giao phép tính cho bộ thực thi, với toán tử định sẵn và verifier nghiệp vụ. | PoT ủng hộ việc tách biểu đạt lập luận khỏi tính toán. Ở dự án, A sau repair cho thấy chạy được chương trình vẫn có thể trả sai hàng loạt nếu chọn sai dữ liệu hoặc công thức. Với C2.2, phải đo riêng độ đúng kế hoạch và độ đúng đáp án. Mức tăng báo trong PoT thuộc các benchmark và mô hình của bài. [Bài gốc](https://arxiv.org/abs/2211.12588) |
| **FinQA** của Chen và cộng sự và **ViNumQA** của Le và cộng sự | Có chương trình trung gian và đáp án số. C2.2 có kế hoạch tra cứu theo mã/kỳ/phạm vi và tính trên kho VN30, rồi trả trạng thái và trace. ViNumQA là đối chiếu gần về suy luận số tiếng Việt với 4.074 bộ câu hỏi–chương trình–đáp án, gồm 2.069 mẫu tiếng Việt gốc và 2.005 mẫu dịch. | Điểm 27/27 kế hoạch chuẩn gần với phép thử bộ thực thi khi đã có chương trình đúng. Để đo mô hình tốt hơn, cần đo độ đúng theo cấu trúc kế hoạch và tương đương công thức. So sánh chuỗi JSON nguyên văn có thể bỏ sót hai kế hoạch tính tương đương. [FinQA](https://aclanthology.org/2021.emnlp-main.300/) · [ViNumQA](https://aclanthology.org/2025.vlsp-1.25/) |
| **TAT-QA** của Zhu và cộng sự và **DocFinQA** của Reddy và cộng sự | TAT-QA xử lý dữ liệu bảng kết hợp văn bản và suy luận định lượng. DocFinQA đặt bài toán trên báo cáo dài. Dự án truy vấn snapshot đã chuẩn hóa và truy vết ô về báo cáo. | Đơn vị và thang đo là trọng tâm đúng của Output Contract. Dự án mới kiểm trên lớp dữ liệu sau ETL và các nguồn đã đối chiếu. Demo PDF cho thấy đường dẫn bằng chứng khi có locator. Các kết quả này chưa đo năng lực trích xuất trực tiếp từ văn bản báo cáo dài. [TAT-QA](https://aclanthology.org/2021.acl-long.254/) · [DocFinQA](https://aclanthology.org/2024.acl-short.42/) |
| **BizBench**, Krumdick và cộng sự | Tách kỹ năng đọc dữ liệu, chọn công thức và sinh chương trình tài chính. Các lỗi A/B của dự án cũng chia được theo ba chặng này. | Hợp lý khi đánh giá từng chặng thay vì chỉ đếm code chạy được. Qua dữ liệu dự án, mã Pandas qua sandbox hoặc JSON hợp lệ vẫn cần được kiểm theo Gold ở kỳ, đơn vị và phạm vi. [BizBench](https://aclanthology.org/2024.acl-long.452/) |
| **FinStat2SQL**, Nguyen và cộng sự, và bộ dữ liệu **ViFinQA** | FinStat2SQL là đối chiếu sát cho nhánh D. Bài dùng pipeline Text-to-SQL theo chuẩn báo cáo tài chính Việt Nam, dữ liệu tổng hợp để tinh chỉnh 7B và báo **61,33% accuracy** với độ trễ dưới **4 giây** trong thiết lập của bài. ViFinQA gần về tiếng Việt và quy mô kho BCTC. | D mới có kiểm tích hợp. Điểm FinStat2SQL gắn với nhiệm vụ SQL, dữ liệu, mô hình đã tinh chỉnh và thiết bị của họ. Điểm C2.2 đo hành vi và số trên Dev của nhóm. Có thể đối chiếu về cách tách entity, sinh truy vấn và sửa lỗi. Với ViFinQA, báo cáo dùng thẻ dữ liệu để so phạm vi. [FinStat2SQL](https://aclanthology.org/2025.inlg-main.27/) · [Thẻ ViFinQA](https://huggingface.co/datasets/HuuDong03uet/ViFinQA) · [Tổng quan của nhóm](docs/research/tong-quan-tai-lieu.md) |
| **MAO-ARAG** của Chen và cộng sự và **Bridging Finance and AI** của Khan và cộng sự | MAO-ARAG dùng planner điều phối các mô-đun và tối ưu chi phí. Bài khảo sát nhấn mạnh vai trò công cụ/dữ liệu trong ứng dụng tài chính. Điều này phù hợp với thiết kế planner–executor và hướng B0 cho câu tra cứu, C2.2 cho câu ghép. | C2.2 hiện là pipeline có kế hoạch JSON và verifier, còn MAO-ARAG huấn luyện bộ điều phối RAG. Hai bài là căn cứ thiết kế, điểm F1 và cấu hình của họ không cùng bài toán với dự án. Bộ định tuyến mới được thăm dò ngoại tuyến. [MAO-ARAG](https://arxiv.org/abs/2508.01005) · [Bài khảo sát](https://doi.org/10.21203/rs.3.rs-6614220/v1) · [Rà bài của Cúc](docs/qa/doi-chieu-bai-bao-20261221.md) |
| **PRACTIQ** của Dong và cộng sự và **Selective QA** của Kamath và cộng sự | Làm rõ câu mơ hồ và cân bằng độ phủ với rủi ro trả sai. Với dự án, ROE có thể mơ hồ phạm vi, cùng một số có thể sai kỳ/đơn vị và dữ liệu có thể thiếu theo ngày hỏi. | Tách đúng hành vi, trả lời, sai trong số đã trả lời và sai âm thầm là phù hợp. D425/D426 ở Dev có dấu hiệu gợi ý hỏi lại, nên điểm các ca này chưa đo đầy đủ khả năng tự nhận biết mơ hồ. Cần đánh giá trên câu không nhắc hành động và kiểm câu rõ có bị hỏi thừa. [PRACTIQ](https://aclanthology.org/2025.naacl-long.13/) · [Selective QA](https://aclanthology.org/2020.acl-main.503/) |

### 4.1. Phần đã đủ căn cứ để đưa vào báo cáo

1. **Kiến trúc có giá trị kỹ thuật rõ.** Dùng mô hình để ánh xạ câu hỏi thành kế hoạch, sau đó truy dữ liệu và tính bằng bộ thực thi. C2.2 kết hợp được điều kiện tài chính Việt Nam về năm/quý/lũy kế, chủ thể hợp nhất, vốn/NCI và cách biểu diễn phần trăm.
2. **Có bằng chứng lỗi trước và sau sửa có thể kiểm lại.** Test mù GĐ3 chỉ ra giới hạn của A/B/C1. Ở GĐ4, 81 lượt kế hoạch chuẩn, trace theo bước, probe đối lập và chấm độc lập cho phép truy lỗi về parser, verifier, lựa chọn dữ liệu hoặc đầu ra. D415 minh họa chính xác phạm vi kết luận. Bản vá chặn được đường sai mẫu số bình quân trong log bộ C, còn bộ D cho thấy một kế hoạch khác dùng lặp cùng hai toán hạng vẫn lọt.
3. **Đối chứng Dev gốc cho thấy cải thiện của hệ thống hoàn chỉnh.** Trên cùng Gold/scorer, C2.2 `f7a601c` hơn C2.1 10 câu đúng hành vi và giảm 13 sai âm thầm. C2.1 đối chứng đã được nâng cấp, nhưng prompt, giao diện, verifier và budget thực tế vẫn có thể khác. Kết quả hỗ trợ lựa chọn phiên bản hệ thống cho vòng tiếp theo, chưa tách được đóng góp riêng của từng thành phần.
4. **Tái lập và minh bạch dữ liệu là phần nổi bật.** Có commit, hash, runtime, transcript và score kèm nhau. Ngoại lệ lệch phiên bản nguồn và nhãn ROE hậu kiểm được giải trình riêng. Demo nối kết quả xuống ô nguồn khi có bằng chứng vị trí.

### 4.2. Điểm yếu và phép kiểm cần làm để củng cố kết luận

| Điểm yếu hiện tại | Hệ quả đối với báo cáo | Phép kiểm phù hợp |
| --- | --- | --- |
| Verifier dựa phần nào vào từ khóa và cách diễn đạt đã thấy | Bộ C mất 5 câu. Bộ D mất 2 câu ở commit sau và vẫn có hai sai âm thầm, trong đó một ca đảo chiều trừ và một ca dùng lặp cùng hai toán hạng. | Dùng trace D403/D415 để thiết kế cặp kế hoạch đối lập. Tách tỷ lệ chặn nhầm kế hoạch đúng và bỏ lọt kế hoạch sai. Dùng tập diễn đạt khác nếu điều chỉnh verifier theo log D. |
| Khó tách tác dụng prompt, Verifier và executor | Chênh lệch giữa C2.1/C2.2 chưa chứng minh lợi ích nhân quả của riêng phân rã hoặc verifier. | Ablation cùng snapshot, Gold, mô hình, seed, ví dụ, context và ngân sách gọi. Giữ một mốc C2.2, lần lượt bỏ verifier hoặc repair, đo thay đổi đầu ra và thời gian theo từng câu. |
| Độ phủ và rủi ro phụ thuộc độ khó | B0 làm tốt Dev-38 trên nguồn khớp Gold, nhưng bản đóng băng chỉ đạt 1/27 trên B và C, 3/27 trên log D. C2.2 trên D trả đúng hành vi 19/27, dùng 44 lượt gọi và mất khoảng 100 phút trên máy thử. | Đo số ca tuyến B0 nhận nhầm, số ca chuyển C2.2, sai âm thầm, lỗi thực thi, thời gian và token. Đăng ký routing như một cấu hình riêng nếu đưa vào đánh giá. |
| Dữ liệu giới hạn 26 mã và họ câu đã biết | Các mẫu niêm phong GĐ4 vẫn thuộc chín họ câu thiết kế. Chọn thành phần VN30 tại một mốc tạo giới hạn bao phủ lịch sử. | Báo theo họ câu, nguồn và thời điểm. Nếu suy rộng sang họ mới hoặc cổ phiếu ngoài mẫu, chuẩn bị tập ngoài miền riêng. |
| Trace và verifier chưa đo đầy đủ độ trung thực | Kết quả đúng có thể xảy ra khi kế hoạch sai nhưng tình cờ cho cùng số. Locator cần đối chiếu ngoài ở các ô được gắn nhãn. | Thêm phép hoán đổi đầu vào/cặp đối lập để kiểm hành vi, so khớp kế hoạch theo toán tử và ô nguồn. Dùng bootstrap ghép cặp theo họ nếu báo độ bất định. [Hướng dẫn kiểm định NLP](https://aclanthology.org/P18-1128/) |
| Tái lập phụ thuộc runtime và provenance đầu vào | Hai lượt cùng máy tại `f112091` trùng quyết định nhưng lệch thời gian. Probe trước đó trên hai máy đã lệch ngay phản hồi đầu. Manifest D còn hai trường hash câu hỏi khác nhau. | Giữ cố định model digest, phiên bản runtime, phần cứng, context, timeout và snapshot. Đối chiếu hash byte của câu hỏi với ZIP đã đăng ký trước khi ký hồ sơ. |

**Đánh giá tổng thể.** Điểm mạnh của phần TV3 là nguyên mẫu thực thi có ràng buộc nghiệp vụ, khả năng truy vết đến ô nguồn và thí nghiệm có thể kiểm lại. C2.2 đạt 21/27 lặp lại trên Dev gốc và 19/27 trên bộ D, giúp đánh giá độ nhạy với cách diễn đạt ở đúng commit chạy. Bộ D chạm ngưỡng giảm tối đa và có hai sai âm thầm. Điểm mới có thể trình bày là **thiết kế, tích hợp và đánh giá hỏi đáp tiếng Việt trên snapshot VN30 có kiểm kỳ, phạm vi tài chính và truy vết**, trong phạm vi tài liệu đã đối chiếu. Bằng chứng hiện tại thuộc các họ câu Dev và chưa có phép đo mù GĐ4 để đánh giá khả năng khái quát hoặc mức phù hợp cho quyết định tài chính.

## 5. Nguồn bằng chứng có trên máy và bàn giao

| Bằng chứng | Nơi tra cứu và trạng thái |
| --- | --- |
| Kết quả chạy 7B tại `f7a601c` | Bốn ZIP trong `artifacts/phase4/` gồm hai lượt Dev-27 gốc, bộ C và Dev-38 PDF-candidate. Khi soạn báo cáo đã đọc `runtime-metadata.json`, `score/aggregate.json` và kiểm cả bốn SHA-256 theo sidecar, đều khớp. [Danh sách gói và digest](artifacts/phase4/tv5-log-handoff.md) |
| Kết quả chạy 7B tại `f112091` | Bốn ZIP gồm [Dev-27 lượt 1](artifacts/phase4/dev27-original-01-f112091-lanh.zip), [Dev-27 lượt 2](artifacts/phase4/dev27-original-02-f112091-lanh.zip), [Dev-38](artifacts/phase4/dev38-pdf-candidate-f112091-lanh.zip) và [bộ D](artifacts/phase4/dev27-paraphrase-d-f112091-lanh.zip). Đã kiểm SHA-256 của cả bốn gói và đọc bảng chấm, log theo câu. [Biên bản và tệp SHA-256](artifacts/phase4/tv5-log-handoff.md) |
| Dữ liệu và log trung gian | `runs/phase4/` có batch summaries các bản 3B/7B, gói Dev B/C, log đối chứng C2.1, probe hai máy và kết quả chấm cục bộ. Một phần nằm trong thư mục Git ignore nên máy khác có thể thiếu. Dùng biên bản và danh mục artifact để yêu cầu đúng bản qua kênh nội bộ. [Nhật ký đường dẫn](docs/qa/phase4-tv3-dev-experiments-20261220.md) |
| Gold/scorer và số liệu độc lập | Dùng phiếu TV5 và digest bộ chấm đã khóa làm nguồn cho số liệu công bố. Gold lịch sử và Gold kỳ ROE có điều kiện phục vụ hai mục tiêu khác nhau. [Bàn giao cổng Dev](docs/qa/phase4-dev-gate-handoff-20261227.md) · [Quyết định kỳ ROE](docs/qa/tv5-gd4-dev-c-va-roe-period-decision-20261228.md) |
| Mã nguồn cá nhân và tích hợp | Mốc GĐ1 `1cf2245/e12e55d`, GĐ2 `2928158/12341d1/85b1e8f`, GĐ3 `c0fea83/3c939e9/300890b`, GĐ4 `cb6a78a/f7a601c/72c7426/21bb369`, demo `4d06a9d`, tích hợp runner `ee768bf`, mốc mã chạy đã rà `f112091`. Các mốc nằm trong lịch sử `main`. |
| Dữ liệu và trạng thái khóa | Đầu vào bộ D đã được kiểm SHA-256, dùng đủ 27 câu và đối chiếu với Gold Dev-27. Kết quả chạy D đã công bố tại `3cf37d2`. Gói 36 câu phiên mù GĐ4 còn niêm phong theo hồ sơ hiện tại. [Trạng thái và phân công](cần%20làm%20cuối%20cùng.md) |

### Lệnh kiểm ngoại tuyến để tái lập phần kỹ thuật

Chạy ở thư mục gốc repo. Test kế hoạch chuẩn cần Snapshot v2.0 và ZIP Dev gốc ở đường dẫn quy định trong test. Smoke dùng câu giả lập và mock LLM.

```powershell
python -m pytest tests/c22/test_c22_dev27_gold_plans.py tests/c22/test_c22_round2_tv2.py
python -m pytest tests/test_tv4_blind.py tests/test_b0_frozen.py -rs
python scripts/tv4_blind.py smoke runs/phase4/bao-cao-smoke-moi
python scripts/tv4_blind.py verify runs/phase4/bao-cao-smoke-moi
# Khi đã có Streamlit và muốn mở demo
streamlit run scripts/demo_m5_app.py
```

Lệnh chạy mô hình thật, bảng tham số, quy tắc nhận gói và cách chấm lại có trong biên bản cổng Dev. Cần phân biệt giữa chạy lại mô hình theo cấu hình khóa và chấm/phát lại log. [Lệnh và quy trình bàn giao](docs/qa/phase4-dev-gate-handoff-20261227.md#lệnh-chạy-trên-máy-đã-thống-nhất)
