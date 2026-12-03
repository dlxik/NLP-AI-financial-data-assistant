# Kiểm tra tích hợp các nhánh — 28/11/2026

## Bản bàn giao GĐ1 v0.3 ngày 03/12/2026

Theo ủy quyền của Hiền, chốt phiên bản chạy pilot hồi cứu cho ngày hỏi 22/11/2026. **Phần chạy tích hợp đã đạt. Phase Gate 1 được nhóm chấp thuận theo Linh thông báo ngày 03/12/2026; phương pháp TV5 là Linh rà bản trợ lý chuẩn bị, không phải tính mù độc lập.** Xem [biên bản](../../benchmark/phase1/HANDOFF.md) và [phiếu TV5](../../benchmark/phase1/TV5_SAMPLE.md).

| Hạng mục | Kết quả kiểm trên v0.3 |
|---|---|
| Snapshot | FPT, HPG, MWG, VCB, TCB đều có 23 quý liên tiếp từ 2021Q1 đến 2026Q3. Có 1.008 dòng, 115 PDF quý mở được và khớp SHA-256. Báo cáo năm VCB được lưu riêng. |
| Gold | Đã sửa doanh thu HPG riêng quý IV và tính lại các câu phụ thuộc. 27/27 ô bằng chứng khớp Snapshot đến đơn vị VND. Các số năm và số so sánh đã điều chỉnh dùng đúng phiên bản PDF dẫn trong Gold. Bản v0.3 dùng một số ô từ bảng chép PDF của TV4, nên phép so khớp này là kiểm tra tích hợp. |
| B0 và bộ chấm | Trên **CSV 5 năm**, cả `default` và `clarify` đều đúng hành vi 30/30, trả lời đúng 24/24 câu đã trả lời, 0 lỗi âm thầm, đúng 5/5 dòng bảng. Cả 6 cặp CP01–CP06 phân biệt được hai vế. P28 chỉ cấp các ô được phép từ chính CSV này. Các ca tấn công bộ chấm đã chạy đạt. |
| Ngân hàng và ROE | Giữ VCB và TCB trong mẫu chính. Dùng riêng thu nhập lãi thuần (NII), tổng thu nhập hoạt động (TOI) và thu nhập lãi gộp theo nguồn. Ô lãi gộp thiếu được xử lý là thiếu đầu vào. GĐ2 dùng LNST cổ đông mẹ chia VCSH cổ đông mẹ bình quân. Câu pilot nào chỉ rõ ROE tổng tiếp tục dùng công thức ghi trong câu. |
| Model | Chọn Ollama cục bộ, `qwen2.5:3b` Q4_K_M, seed 42, nhiệt độ 0. Trên 5 câu ví dụ TV3 × 3 lượt, 15/15 đầu ra hợp lệ, 7.017 token, trung bình 7,47 giây/lượt. Ở câu tăng trưởng VNM, trường số trả 15.750 VND dù lời giải ghi 5%. Kết quả này chỉ đo khả năng trả đúng cấu trúc. |
| Đóng băng | Manifest v0.3 ghim hash CSV, hai ZIP, danh mục PDF, quy tắc, hợp đồng đầu ra, Gold dùng để chấm, bộ chấm, bộ ca tấn công, cấu hình và digest model. Lần chạy hồi cứu chấp nhận các ngày công bố đang ước lượng ở dữ liệu CafeF. Dùng cho backtest tại ngày lịch sử cần xác minh ngày công bố và giữ chuỗi phiên bản báo cáo. |

**Điều kiện đã đóng theo xác nhận của Linh.** Gold có 30/30 mục Hiền tự kiểm; Linh rà 5/5 câu theo phương pháp nhóm chấp nhận. Nhóm chấp thuận quyết định ngân hàng, cặp đối lập và bản đóng băng tại Phase Gate theo Linh báo lại. Không có chữ ký trực tiếp từng thành viên trong repo. [Hồ sơ duyệt](../../benchmark/phase1/HIEN_APPROVAL.md) · [Phiếu của Linh](../../benchmark/phase1/TV5_SAMPLE.md) · [Biên bản](../../benchmark/phase1/HANDOFF.md) · [Manifest bản chốt](../../data/reference/phase1_release_v0.3.json)

### Chạy lại từ thư mục gốc

Trên bản checkout dùng để tái lập, giải nén **cả hai gói nội bộ** vào thư mục gốc dự án. `phase1-handoff-v0.3.zip` chứa Snapshot, script dựng lại, ZIP v0.2 và PDF. `phase1-pilot-review-v0.3-tv4-confirmed.zip` chứa bộ pilot đã đính chính cùng sổ tự kiểm 30/30 của Hiền. Đối chiếu hai hash tại `internal_zip_sha256` và `tv4_self_review.sha256` trong manifest v0.3. Chỉ checkout Git sẽ dùng Gold cũ. Bản kê công khai có URL và hash cho từng PDF quý. [Danh mục 115 PDF](../../data/reference/phase1_pdf_archive_v0.3.csv)

```powershell
$env:PYTHONPATH = 'src'
$facts = 'data/pilot/phase1-v0.3/fact_financials.csv'
Get-FileHash $facts -Algorithm SHA256
python scripts/verify_pilot_pdfs.py --manifest (Resolve-Path data/reference/phase1_pdf_archive_v0.3.csv) --strict --report runs/gd1_pdf_verification.json
python scripts/run_b0_pilot.py --facts $facts --out-dir runs/b0_phase1_v03
python scripts/run_b0_pilot.py --facts $facts --policy clarify --out-dir runs/b0_phase1_v03
python scripts/run_tv3_pilot_check.py --live --repeats 3 --log runs/gd1_qwen_live_rerun.jsonl
node benchmark/phase1/validate.mjs --gate --require-pdfs
```

Lệnh model yêu cầu Ollama có đúng model tại máy. Lệnh cuối báo trạng thái của phần kiểm cá nhân. Kết quả các lần chạy trước v0.3 được giữ dưới đây để truy vết.

## Lịch sử sau sửa P20–P23 ngày 03/12/2026

**Phase Gate 1 vẫn mở.** Trên pilot công khai, B0 hiện đúng hành vi **30/30** ở cả hai chính sách `default` và `clarify`. B0 trả lời 24 câu, sai 0, lỗi âm thầm 0, hỏi thừa 0 và đúng 5/5 dòng bảng được chấm. P20 hỏi quý IV hay cả năm, P21 hỏi chênh lệch tiền hay tỷ lệ, P22 hỏi kỳ và cơ sở ROE, P23 trả chênh lệch tiền so với cùng kỳ. Chạy lại bằng `python scripts/run_b0_pilot.py` và thêm `--policy clarify` cho lượt thứ hai.

| Phần việc | Bằng chứng hiện tại | Phần còn chờ |
|---|---|---|
| Chi (TV1) | Manifest có 115 kỳ báo cáo dự kiến, 5 PDF đã đối chiếu hash. CSV 27 ô có nguồn đến trang và dòng. | Bàn giao Snapshot đủ ≥5 năm cho FPT, HPG, MWG, VCB, TCB kèm phiên bản, hash và đường dẫn kho nội bộ. Git bỏ qua dữ liệu ở `data/raw/`, `data/raw_pdfs/`, `data/pilot/` và `data/snapshots/`. |
| Hiền (TV4) | Đã duyệt theo ủy quyền 30/30 mục sau sửa HPG và MWG. Lệnh kiểm cổng xác nhận hash hiện hành. [Hồ sơ duyệt](../../benchmark/phase1/HIEN_APPROVAL.md) | Theo quy trình hiện hành, 30 mục Hiền tự kiểm vẫn mở. |
| Linh (TV5) | Đã rút 5 câu có seed và chuẩn bị [phiếu đối chiếu độc lập](../../benchmark/phase1/TV5_SAMPLE.md). Các ca tấn công bộ chấm trong `tests/evaluation/test_attack_cases.py` chạy đạt. | Linh tự tra PDF, ghi phép tính/hành động, đối chiếu Gold và ký biên bản. |
| Cả nhóm | CP01–CP06 phân biệt được hai vế trên 27 ô hiện có. CP01–03 so quý với cả năm, CP04 so tỷ lệ với tiền, CP05 đổi tiêu chí xếp hạng, CP06 che một ô đầu vào. | Chạy lại trên Snapshot đã chốt và ghi quyết định nghiệm thu. Giữ VCB/TCB khi chạy pilot. D7 đề xuất giữ ngân hàng trong mẫu chính nếu đủ NII, TOI, LNST và VCSH từ thân báo cáo. |
| Lanh (TV3) | `configs/llm.pilot.json` đang dùng mock. | Chốt provider, model và phiên bản API rồi chạy pilot thật. |

**Phiên bản đề nghị đóng băng.** Mốc Git `0c4b1802e903ead2fd00168e993106c8dd09147e` xác định bộ chấm trong `src/fin_assistant/evaluation/`, các ca tấn công `evaluation/fixtures/attack_cases.json`, hợp đồng đầu ra và đặc tả quy tắc số liệu/thời gian trong `docs/specs/`. Lần chạy trên dùng bộ chấm ở mốc này với hash Gold ghi trong hồ sơ duyệt ngày 03/12. Pilot dùng ROE tổng khi câu nêu rõ, GĐ2 đã chọn ROE cổ đông mẹ. Nhóm còn phải xác nhận phiên bản chính thức tại buổi nghiệm thu.

## Lịch sử tích hợp 03/12/2026 trước lần sửa P20–P23

Đã nhập toàn bộ thay đổi chưa có trên `main` của `cheese` (TV1, đã là tổ tiên),
`cuc` (TV2), `lanh` (TV3), `hien` (TV4) và `linh` (TV5). Phần TV4 chuẩn bị cho GĐ2/GĐ3
được giữ với nhãn **dự thảo/công cụ**, không xem là bằng chứng đã qua các cổng sau.

Lúc tích hợp phát hiện CSV bằng chứng TV1 vẫn giữ HPG FY2024 `138855112131887`
trong khi nguồn/Gold đã được TV4 sửa thành `138855112131387`. Đã tái tạo CSV
từ `source_cells.json` và đổi test so CSV sang `check_exact=True` (mặc định
`assert_frame_equal` đã bỏ qua sai khác 500 VND do dung sai tương đối). P07/P30
giờ khớp Gold. Adapter TV3 cũng đã sửa warning P28 về ngày số dư
`2023-12-31` thay vì nhãn dòng `2023Q4`; có test hồi quy. Script B0 xử lý UTF-8
trên Windows để không văng lỗi khi in kết quả.

Kiểm tra sau sửa: toàn bộ pytest đạt; 20/20 test Node đạt; validator pilot
30 câu/27 ô/35 dòng/6 cặp đạt; validator Dev GĐ2 báo 58 câu/6 cặp. Hai script
pilot TV1→TV2→TV3→TV5 đều có 30/30 đầu ra hợp lệ. B0 `default`:
`N=30`, `A=25`, `W=2`, hành vi đúng `26/30`, lỗi âm thầm `2` (P20/P21),
4 ca chưa đúng hành vi P20–P23. Đây là **B0 trên pilot công khai**, không phải
độ chính xác LLM hoặc Test kín.

**Chưa đạt Phase Gate 1.** `node benchmark/phase1/validate.mjs --gate`
thất bại do hash phê duyệt cũ trong `HIEN_APPROVAL.md` không còn khớp
`source_cells.json` sau sửa nguồn. Không sửa hash/ký thay Hiền để lệnh qua.
Việc cần làm trước khi nhóm quyết định chuyển GĐ2:

1. **TV1/Chi:** hoàn tất và chốt Snapshot pilot 5 mã ≥5 năm cùng PDF gốc,
   phiên bản/ngày công bố theo kế hoạch; bảng 27 ô hiện là bằng chứng pilot,
   không phải Snapshot ≥5 năm. Đồng bộ mọi bản dẫn xuất sau sửa nguồn.
2. **TV4/Hiền:** tự xác nhận lại ô nguồn, tính lại Gold trên bản 5 mã hiện tại,
   nhất là HPG P07/P10/P20/P30; cập nhật hồ sơ duyệt gắn đúng hash phiên bản
   mới. 100 câu GĐ2 và Test khóa nháp chưa thay thế ký duyệt Gold pilot.
3. **TV5/Linh:** lấy mẫu Gold ngẫu nhiên có seed, tự đọc PDF/tính lại và ghi
   `review_register.json`; kết quả phải khớp 100%. Bộ chấm/ca tấn công đã chạy
   nhưng chưa có biên bản TV5 độc lập hoặc xác nhận người thật.
4. **Cả nhóm:** nghiệm thu 6 cặp đối lập trên snapshot chốt, quyết định vai trò
   hai ngân hàng pilot, đóng băng quy tắc ROE/period/warning và bộ chấm. Không
   suy ra đã qua gate từ test tự động. TV2 xử lý P20–P23 để giảm lỗi B0 trước
   mở rộng; trong đó P20/P21 là lỗi trả lời khi Gold yêu cầu hỏi lại.
5. **TV3/Lanh + cả nhóm:** cấu hình/chạy LLM thật khi chọn provider/model và
   môi trường an toàn; hiện `mock`/`TBD_TEAM_LOCK`. Đây là đầu việc vận hành
   tiếp theo, không gộp kết quả B0 vào đánh giá LLM.

Các mục ngày 28–30/11 và 02/12 bên dưới ghi lại các lần kiểm trước.

## Cập nhật 02/12/2026 — TV2 (Cúc): xác nhận ROE, nối dữ liệu TV1 vào B0, chuẩn hóa đầu ra B0

- **ROE đã xác nhận:** `roe_total` (tổng LNST / tổng VCSH, gồm lợi ích CĐ không kiểm soát) được giữ
  cho Gold pilot. `roe_ttm` (cổ đông mẹ) vẫn là chỉ số chính thức và không đổi. B0 chọn theo cơ sở
  mà câu hỏi nêu: không nêu → `roe_ttm` kèm giả định; nêu cơ sở tổng → `roe_total`; nêu cả hai → hỏi
  lại. Chạy qua B0, 7/7 câu ROE của Gold khớp (P13–P17, P29; P28 báo thiếu đúng ô VCSH đầu kỳ MWG
  `2023-12-31`). Chi tiết tại `docs/specs/danh-muc-chi-so-de-xuat.md` mục "Quy ước ROE".
- **Dữ liệu TV1 → Semantic Layer → B0:** `build_pilot_store(fixture_id)` dựng `FactStore` theo đúng
  đường bàn giao của Chi, chỉ dùng các ô mà fixture của câu cho phép. Semantic Layer thêm quy tắc
  9T = FY − Q4 (có `derived_value`, tôn trọng ngày hỏi). Parser B0 sửa 2 lỗi đọc kỳ trên câu thật:
  "theo bản BCTC quý IV" từng bị hiểu là kỳ hỏi, làm P10–P12 (YoY cả năm) **ra YoY quý — sai âm
  thầm**; "tăng bao nhiêu VND" từng bị trả ra % nên nay B0 từ chối có lý do.
- **Đầu ra B0 chuẩn hóa:** `fin_assistant.b0.answer_contract(...)` → `PipelineOutput` (Output
  Contract v0.1). Quy ước nhãn kỳ/metric/token ở `docs/specs/b0-dac-ta.md` mục 7.1 (đề xuất, chờ
  Lanh/Linh chốt). Chạy `python scripts/run_b0_pilot.py`.
- **Kết quả pilot B0 (policy `default`, bộ chấm TV5 v1, gold.json dự thảo):** 30/30 đầu ra hợp
  lệ theo contract; N=30, A=25, W=2, hành vi đúng 26/30, lỗi âm thầm 2, hỏi lại thừa 0, dòng bảng 5/5.
  Policy `clarify` cho cùng kết quả. Bốn câu chưa đạt:
  - P20 ("cuối năm 2024": quý hay năm) và P21 ("tăng bao nhiêu": tuyệt đối hay %): B0 trả lời bằng
    giả định công khai thay vì hỏi lại. Đây là 2 lỗi âm thầm còn lại. Bộ từ vựng mơ hồ của B0
    chưa có hai loại này, kể cả ở policy `clarify`.
  - P22 ("ROE của VCB?"): Gold đòi hỏi lại. B0 hiểu là `roe_ttm` kỳ gần nhất và trả `missing_data`,
    vì snapshot pilot không có LNST/VCSH cổ đông mẹ. Token `period`/`roe_basis` của Gold là
    *chiều thiếu*, không phải lựa chọn, nên TV5 cần chốt cách chấm.
  - P23 (chênh lệch tuyệt đối VND): Semantic Layer chưa có phép `delta`. B0 từ chối có lý do,
    không trả số sai.
- **Chưa phải nghiệm thu:** điểm trên chạy với Gold dự thảo chưa được TV5 kiểm độc lập, trên pilot
  công khai. Không dùng để kết luận về B0 trên tập Test.

## Cập nhật 30/11/2026 — TV1 bàn giao pilot, chốt bộ mã & schema đầu vào

Chi (TV1) đã bàn giao theo ủy quyền toàn quyền của Cúc (TV2). Chi tiết tại
[`docs/data/tv1_pilot_handoff.md`](../data/tv1_pilot_handoff.md).

- **Bộ mã:** chốt `FPT, HPG, MWG, VCB, TCB` — đây là bộ TV1; TV4 đã đổi 30 câu, Gold,
  27 ô nguồn và manifest PDF theo bộ này ngày 30/11. `VNM`, `CTG` vẫn là mã `KEEP`
  nhưng không có cờ `is_pilot`.
- **Schema:** `fin_assistant.etl.semantic_adapter.build_fact_store(...)` chuyển
  `fact_financials` (TV1) sang `FactStore` (TV2): ánh xạ `item_code`, `scope`,
  `report_version` chữ → int, `FY` → `YTD`/`Q4`. Có test trên snapshot pilot thật.
- **Dữ liệu:** 27 ô nguồn của TV4 được dựng thành
  `data/reference/tv4_evidence_fact_financials_v0.1.csv` (đã commit, tạo lại được từ
  `python -m fin_assistant.etl.pilot_snapshot`).
- **PDF:** đã tải 5 PDF nguồn về `data/raw/pdfs/<TICKER>/` (không commit) và đối chiếu
  **5/5 SHA-256 khớp**; biên bản tại `data/reference/pilot_pdf_verification.json`.
  `node benchmark/phase1/validate.mjs` cũng báo `5/5 local PDF hashes`.
- **ROE:** giữ `roe_total` (tổng LNST / bình quân tổng VCSH) của Gold TV4; thêm chỉ số
  `roe_total` vào danh mục TV2 với `official=False`. `roe_ttm` (cổ đông mẹ) giữ nguyên.
  7/7 ROE Gold khớp khi chạy qua `get_metric(..., "roe_total", "2024Q4")`.
- **Còn lại:** Gold TV4/PDF chưa có người tự đọc lại (TV5 chưa truy ngược độc lập);
  adapter B0 → Output Contract và chấm TV5 vẫn chờ Lanh/Linh.

Các nhận định "chưa có" bên dưới là trạng thái ngày 28/11; phần nào đã xử lý được ghi
rõ tại từng mục.

## Phạm vi đã hợp nhất

Tích hợp `origin/main` (pilot TV4), `origin/cheese` (TV1), `origin/cuc` (TV2),
`origin/lanh` (TV3), `origin/linh` (TV5) và giữ lịch sử commit của từng nhánh.

Đã gom mã Python dưới `src/fin_assistant/{etl,semantic,b0,pipelines,evaluation}`;
test nằm trong `tests/` theo phân hệ; tài liệu TV1 chuyển vào `docs/data/`.
`pyproject.toml` là cấu hình gói và test chung, dependency ETL tùy chọn nằm ở
`.[etl]`. `.gitignore` hợp nhất quy tắc loại dữ liệu thô, snapshot, PDF và Test kín.

## Kiểm tra đã chạy

- `python -m pytest -q`: toàn bộ test hiện có đạt sau khi di chuyển ETL.
- `node benchmark/phase1/validate.mjs`: đạt kiểm tra nội bộ 30 câu, 27 ô,
  6 cặp đối lập. Máy tích hợp không có 5 PDF gốc nên bước hash PDF là `0/5`.
- `node benchmark/phase1/validate.mjs --gate`: chưa đạt cổng Giai đoạn 1;
  Hiền đã duyệt kết quả kiểm chứng qua trợ lý cho 30/30 câu, nhưng trường
  tự đọc nguồn/tự tính tay của Hiền và kiểm tra độc lập TV5 vẫn chưa xác nhận.
  Việc duyệt qua trợ lý được ghi riêng trong `benchmark/phase1/HIEN_APPROVAL.md`
  và `review_register.json`, không tương đương kiểm tra độc lập của TV5.

Các test trên kiểm tra từng phân hệ riêng; chưa chứng minh luồng ETL → B0/LLM →
chấm benchmark chạy được trên dữ liệu thật.

## Việc cần chốt theo thành viên

### TV1 — Chi: ETL và dữ liệu

> **Cập nhật 30/11/2026:** mục 1 đã giải quyết bằng cách TV4 đổi sang bộ của TV1;
> mục 2 đã có adapter được test trên snapshot thật; mục 3 đã có 5 PDF pilot đối chiếu
> hash (27 ô số). Snapshot 5 năm GĐ2 vẫn chưa có.

1. ~~Pilot TV1 chọn `FPT, HPG, MWG, TCB, VCB`; bộ 30 câu của TV4 dùng
   `FPT, HPG, VNM, VCB, CTG`, khác 2 mã.~~ **Đã chốt 30/11/2026:** TV4 đổi sang bộ
   `FPT, HPG, MWG, VCB, TCB`; 30 câu/Gold được sinh lại từ số liệu thật của MWG/TCB.
2. Schema TV1 dùng `consolidation_scope`, `entity_group`, `report_version` dạng
   chữ (`original/reviewed/audited/restated`) và mã khoản mục như `net_revenue`.
   `FactStore` TV2 yêu cầu `scope`, bảng công ty có `group`, version dạng số nguyên,
   mã khoản mục như `IS.NET_REVENUE`; `FY` cũng cần quy ước thành YTD/Q phù hợp.
   Chưa có adapter được nhóm duyệt, nên không đưa trực tiếp Snapshot TV1 vào TV2.
3. Manifest 115 báo cáo TV1 mới là checklist có trạng thái `PENDING`; repo chưa có
   Snapshot 5 năm hoặc PDF nguồn để xác minh tại máy tích hợp.

### TV2 — Cúc: Semantic Layer và B0

> **Cập nhật 30/11/2026:** mục 2 đã chốt theo hướng giữ Gold TV4 — thêm `roe_total`
> (tổng LNST / tổng VCSH, `official=False`) thay vì đổi `roe_ttm`. Mục 1 đã có adapter
> TV1 → `FactStore`; adapter B0 → `PipelineOutput` của TV3 vẫn chờ.

1. Semantic và B0 có test riêng; B0 trả object `{method, question, result, ...}`.
   TV3/TV5 nhận các trường Output Contract ở cấp cao nhất như `question_id`,
   `answer_type`, `metric`, `status`. Cần hàm chuyển B0 → `PipelineOutput` trước
   khi đánh giá chung.
2. ROE pilot TV4 dùng **tổng** LNST và **tổng** vốn chủ, gồm lợi ích cổ đông
   không kiểm soát. ROE mặc định của TV2 là LNST/vốn chủ **thuộc cổ đông mẹ**.
   Đây là hai chỉ số khác nhau; phải chọn quy ước Gold và semantic trước khi chấm.
3. Nhánh TV2 đã có một phần Giai đoạn 2 (14 chỉ số và B0). Báo cáo coverage riêng
   của TV2 đo trên dữ liệu giả lập, chưa xác nhận tính đúng với Snapshot thật.

### TV3 — Lanh: LLM pipeline và sandbox

1. Cấu hình pilot vẫn `provider=mock`, model và API version là `TBD_TEAM_LOCK`.
   Chưa có đo độ ổn định với model thật, phương pháp A/B/C hay demo hoàn chỉnh.
2. Output Contract v0.1 có `ratio` cho tỷ lệ và 16 WarnCode dạng chữ thường.
   Gold TV4 dùng đơn vị `pct` với giá trị theo phần trăm, và mã như
   `BANK_REVENUE_UNDEFINED`, `MISSING_OPENING_EQUITY`. Cần quy tắc chuyển đổi
   đơn vị và mã trước khi kết nối với TV5; không đổi Gold gốc âm thầm.

### TV4 — Hiền: Benchmark và Gold

**Cập nhật xử lý 29/11/2026:** Đã có `benchmark/phase1/export-evaluation.mjs`
và bản xuất `benchmark/phase1/evaluation/gold.json` (30 GoldCase dự thảo),
chuyển `pct` → `ratio` và hai mã cảnh báo tương ứng. 6 test Node của adapter
đã đạt; Gold gốc không đổi. Chưa chạy bộ chấm Python trên máy xử lý, chưa chốt
candidate token, kỳ của warning, định dạng kết quả xếp hạng với TV3/TV5.
Xem `benchmark/phase1/evaluation/README.md`. Các nhận định “chưa có bản chuyển
đổi được duyệt” bên dưới vẫn đúng: bản xuất mới là đề xuất, chưa được nhóm duyệt.

**Tr?ng th?i sau h?p nh?t 02/12/2026:** hai giai ?o?n c?ng d?ng b? m?
FPT, HPG, MWG, VCB, TCB. Pilot Giai ?o?n 1 theo c?p nh?t main ng?y 30/11
?? sinh l?i 30 c?u/Gold t? ? ngu?n m?i v? gi? ROE t?ng (roe_total), v?i ch? s?
h? tr? t??ng ?ng trong Semantic Layer. Giai ?o?n 2 tr?n nh?nh Hi?n v?n d?ng
ROE c? ??ng m? theo benchmark/phase2/decisions.json; kh?ng ??i t?n ch? s? r?i
tr?n Gold gi?a hai b?. Gi? l?ch s? ??nh ch?nh ? doanh thu HPG ng?y 29/11.

Hash ki?m to?n v? b?n chuy?n ??i ???c t?i t?o t? d? li?u sau merge. H? s? duy?t
pilot tr?n main ???c gi? nguy?n; kh?ng t? ??nh d?u hien_checked_source hay m?u
TV5 ?? xong. Phase Gate v?n ch? ki?m tra ??c l?p v? nghi?m thu c?a nh?m.

1. Pilot 30 câu đã có trên `main`; việc push nhầm không làm mất nội dung. Hồ sơ
   ghi Hiền đã duyệt kiểm chứng do trợ lý thực hiện. Các trường Hiền tự đọc nguồn,
   tự tính và TV5 kiểm tra độc lập vẫn chưa được xác nhận.
2. Gold ở `benchmark/phase1/pilot_gold.json` dùng schema riêng
   (`expected_action`, `rows`, `required_warning`, `clarification`). Bộ chấm TV5
   nhận `status`, `answer_type`, `metric`, `required_warning_codes`.
   Chưa có bản chuyển đổi Gold được duyệt; cần chốt cùng chính sách ROE, đơn vị
   và cảnh báo ở trên.
3. Các PDF nguồn không nằm trong repo. Manifest có URL và SHA256 để tải đúng bản;
   kiểm tra hash cần chạy lại ở máy có PDF.

### TV5 — Linh: Bộ chấm và QA

1. Bộ chấm v1 và fixture tấn công đã có test riêng, nhưng chưa chạy trên 30 câu
   pilot của TV4 vì schema Gold và Output Contract chưa được chốt.
2. Chưa có biên bản TV5 truy ngược mẫu Gold về PDF và chưa thực hiện phiên
   tấn công bộ chấm với đầu ra pilot thật. Giao thức kiểm toán 100 giá trị mới là
   biểu mẫu; kiểm toán thực tế chờ Snapshot TV1 ở Giai đoạn 2.

## Thứ tự kết nối tiếp theo

1. ~~Nhóm chốt 5 mã pilot và định nghĩa ROE; TV4 xác nhận Gold tương ứng.~~
   **Đã chốt 30/11/2026** bởi Chi/Cúc: bộ `FPT, HPG, MWG, VCB, TCB`; `roe_total`
   giữ nguyên như Gold TV4, `roe_ttm` không đổi.
2. ~~TV1/TV2 chốt hợp đồng `fact_financials`, version và mã khoản mục; tạo adapter
   có test trên Snapshot mẫu và đối chiếu PDF.~~ **Đã xong:** `semantic_adapter.py`
   + `tests/etl/test_pilot_handoff.py`; PDF pilot 5/5 khớp hash. Việc còn lại là
   nâng lên Snapshot v1.0 5 năm ở GĐ2.
3. TV3/TV5 chốt Output Contract, đơn vị phần trăm, mã cảnh báo; tạo bộ chuyển
   B0 và Gold TV4 vào schema chấm chung.
4. TV5 chấm pilot, tự kiểm mẫu nguồn và chạy tấn công bộ chấm; sau đó mới xét
   Phase Gate Giai đoạn 1.

## Cập nhật TV4 — 29/11/2026, bộ Giai đoạn 2 v1

Hiền đã chọn FPT/HPG/MWG/VCB/TCB và ROE cổ đông mẹ. Đã chuẩn bị 100 câu
(58 Dev công khai, 42 Test cục bộ được ignore) kèm Gold sơ bộ từ 5 PDF/80 ô nguồn
và bảng giả lập có nhãn. Khóa hash danh sách Test là bản nháp do trợ lý tạo;
review độc lập TV5, kiểm rò rỉ ngữ nghĩa và Snapshot v1.0 vẫn chờ nghiệm thu.
Xem benchmark/phase2/README.md và audit-summary.json; không suy ra Phase Gate đã đạt.

Nghi vấn doanh thu FY2024 HPG trên nhánh Linh được trợ lý đọc lại ảnh trang PDF 6:
đúng là 138.855.112.131.387 VND, bản chép cũ cao hơn 500 VND. Đã sửa nguồn sinh,
tái tạo Gold/bản xuất phụ thuộc và chạy validator. Không tự ghi xác nhận của Hiền/TV5.
