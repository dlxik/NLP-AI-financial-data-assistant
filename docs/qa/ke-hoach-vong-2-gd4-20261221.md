# Kế hoạch cải thiện C2.2, vòng 2

Ngày 21/12/2026 · Gửi Chi, Cúc, Lanh, Hiền, Linh · Rà trên `main` tại `95d6da9` · Tiếp nối [kế hoạch ngày 18/12](ke-hoach-cai-thien-gd4.md) · Không gọi mô hình, không mở 36 câu giữ riêng

## Kết luận

**Chưa đủ điều kiện chạy mù.** Ngưỡng Dev là đúng ít nhất 19/27 và tối đa 2/27 sai âm thầm. Kết quả gần nhất của C2.2 v0.7.1, chế độ `repair`:

| Mô hình | Số câu đã chạy | Đúng hành vi | Sai âm thầm |
|---|---:|---:|---:|
| qwen2.5:3b | 27/27 | 6 | 3 |
| qwen2.5:7b | 9/27 | 8 | 1 |

**Chưa suy được điểm 27 câu từ kết quả 8/9 của 7B**, vì đó là 9 câu cơ bản của 9 họ. 18 câu còn lại dài hơn gấp đôi (mục 2.5).

Cần cải thiện hai phần:

- **Mô hình và verifier** (mục 3). Bộ thực thi đã tính đúng cả 27 câu khi nhận kế hoạch chuẩn, nên lỗi còn lại nằm ở bước lập và kiểm kế hoạch.
- **Quy ước chấm GĐ4** (mục 4). Bản hiện tại sẽ loại mọi lượt C2.1 và C2.2 của phiên mù, và chấm sai một số câu trả lời đúng số. Phải sửa trước khi khóa.

**Ba quyết định đã chốt ngày 21/12:**

1. Dùng qwen2.5:7b làm mô hình chính cho cả C2.1 và C2.2, giữ 3B làm kết quả phụ trên Dev.
2. Giữ Snapshot v2.0 cho tới khi chạy mù xong.
3. Chạy mù chỉ ở chế độ `repair` và suy điểm `first_pass` từ cùng lượt chạy (mục 2.4). Số lượt chạy thật là 252, gồm 36 lượt B0 và 216 lượt của C2.1, C2.2 với 3 seed. Bảng điểm vẫn đủ 468 dòng.

Ba quyết định này thay cho mô hình 3B và lịch 468 lượt chạy trong [kế hoạch ngày 18/12](ke-hoach-cai-thien-gd4.md) và [hướng dẫn chạy mù](tv4-gd4-chay-mu.md).

## 1. Việc chưa xong

| Việc | Hiện trạng | Người |
|---|---|---|
| Chạy 7B trên đủ 27 câu Dev | Mới có 9 câu cơ bản, đều đã dùng để sửa qua nhiều vòng. Chưa có mốc v0.7.1 trên 18 câu còn lại | Lanh |
| Thay ví dụ trùng câu Dev trong prompt | Hai ví dụ của v0.7 gần như trùng D413 và 6 câu nợ/vốn | Lanh |
| So công bằng C2.1 với C2.2 | Prompt C2.1 không có ví dụ câu hỏi kèm JSON. Mã C2.1 từ chối `equity_total`, `nci` và không trả được đơn vị `times` | Cúc, Lanh |
| Thống nhất nhãn FY và TTM của câu ROE, ROA | Dev 27 dùng `FY`, Dev 38 dùng `TTM`, nên có cách giải đúng số vẫn bị chấm sai (mục 4.1) | Hiền, Linh, Cúc |
| Chạy C2.2 trên nguồn `pdf-candidate` | Linh đã xác nhận nguồn ngày 21/12, chưa chạy mô hình | Lanh |
| Lệnh chấm GĐ4 | `evaluate_phase4` mới được gọi trong test. Chưa có lệnh xuất tệp quyết định mà `tv4_compare.py` cần | Linh |
| PDF cho 36 câu giữ riêng | Cần 52 báo cáo. Workspace hiện chưa có `runs/phase4/tv4-v1/handoff/tv1-source-review.zip` hoặc manifest/keeper chứa đúng 52 nguồn; không thay bằng tập PDF khác. | Chi cung cấp nguồn; TV5 kiểm SHA và rà |
| Xác nhận bảng đối chiếu 26 ô lệch và 4 ô thiếu | Biên bản trợ lý đã đưa lên `docs/qa/phase4-26-4-cell-reconciliation.md`; chi tiết từng ô ở `data/reference/phase4_26_4_cell_reconciliation_v1.json`. Kết quả vẫn chờ xác nhận người thật. | Chi/TV4 xác nhận |
| Rà câu hỏi lại trong 36 câu | Chưa ghi nhận kết quả | Hiền |
| Đối chiếu hai bản nhãn, khóa Gold | Chờ PDF và quy ước chấm | Hiền, Linh |
| Sửa và xác nhận quy ước chấm GĐ4 | Vẫn là bản ứng viên, có hai lỗi phải sửa trước khi ký (mục 4) | Linh, cả nhóm |
| Biên bản nghiệm thu GĐ3 | Hồ sơ ngày 15/12 ghi đang chờ ký | Cả nhóm |

Mục 2 dùng [kết quả TV2 thử C2.2 với cách diễn đạt khác](tv2-gd4-c22-dien-dat-khac-20261221.md). Báo cáo này và script `probe_c22_paraphrases.py` cần có trên `main` trước khi Lanh bắt đầu v0.8.

## 2. Vì sao điểm Dev chưa tăng thật

### 2.1. Ví dụ trong prompt trùng câu Dev

Trên Dev 38, v0.6 lên v0.7 tăng từ 21 lên 27 câu. Bỏ 6 câu nợ/vốn trùng ví dụ thì chỉ còn từ 21 lên 22 trên 32 câu. Điểm v0.7 và v0.7.1 cần ghi kèm lưu ý này.

### 2.2. Verifier phụ thuộc vào cách đặt câu

Verifier được thử với kế hoạch đúng và kế hoạch sai điển hình của 6 câu Dev. Bản vá thử mở rộng danh sách cụm từ, chỉ chạy trên bản sao tạm.

| Bộ câu | Chặn nhầm kế hoạch đúng, hiện tại → vá | Bỏ lọt kế hoạch sai, hiện tại → vá |
|---|---:|---:|
| 6 câu Dev gốc | 0 → 0 | 1 → 1 |
| 24 cách hỏi TV2 đã soạn | 10 → 0 | 10 → 4 |
| 12 cách hỏi mới, soạn trước khi thử bản vá | 5 → 2 | 5 → 5 |

Bản vá không chặn kế hoạch chuẩn nào của 27 câu Dev. Tuy vậy, **thêm cụm từ sửa được câu đã thấy nhưng chỉ giúp một phần với câu mới**. Vì vậy vòng này cần đổi cả cách xử lý lỗi, không chỉ thêm từ khóa. Các câu này do người viết chọn để tìm điểm yếu, không phải mẫu ngẫu nhiên.

### 2.3. Điểm dao động giữa các lần chạy

Ở v0.7.1 với 3B, D401 đúng trong `first_pass` nhưng sai trong `repair`. Lượt gọi đầu của hai chế độ dùng cùng prompt, seed và `temperature = 0`, nên nếu mô hình cho kết quả ổn định thì D401 phải đúng ở cả hai. Vì thế chưa nên coi chênh lệch 1–2 câu là cải thiện khi chưa đo độ dao động.

### 2.4. Chạy riêng `first_pass` là không cần thiết

Trong lượt `repair`, câu xong sau một lần gọi thì kết quả đó cũng là `first_pass`. Câu cần gọi thêm thì `first_pass` tính là chưa đạt. Cách này loại bỏ dao động ở mục 2.3 khi so hai chế độ và giảm thời gian chạy.

| C2.2 với 7B, 36 câu × 3 seed | Thời gian ước tính trên máy Lanh |
|---|---:|
| Chạy riêng hai chế độ | 5,2 giờ |
| Chỉ chạy `repair` | 3,0 giờ |

Ước tính dựa trên trung bình 74,6 và 100,2 giây mỗi câu đo ở 9 câu Dev. Thời gian của C2.1 với 7B chưa đo.
Con số thật có thể cao hơn vì 9 câu này ngắn. Lanh ước tính lại sau lượt chạy mốc (mục 3).

### 2.5. 7B mới chạy các câu cơ bản

Bộ Dev có mỗi họ một câu cơ bản, một câu nhiều bước và một biến thể. Cách lấy mẫu của Lanh chọn câu đầu tiên của mỗi họ, tức là câu cơ bản.

| | 9 câu 7B đã chạy | 18 câu chưa chạy |
|---|---:|---:|
| Số bước trung bình của kế hoạch chuẩn | 3,25 | 7,06 |
| Câu cần từ 4 bước trở lên | 1/8 | 15/17 |
| 3B v0.7.1 làm đúng, chế độ `repair` | 3/9 | 3/18 |

Hai dòng đầu không tính D425 và D426 vì là câu hỏi lại. Một số câu có lời giải ngắn hơn kế hoạch chuẩn, nhưng 18 câu này vẫn cần trung bình khoảng 5,4 bước.

- **Để đạt 19/27, 7B phải đúng thêm 11/18 câu** nếu giữ được 8/9 câu cơ bản.
- **Ví dụ dài nhất trong prompt chỉ có 5 bước**, trong khi 9 câu Dev cần từ 6 bước trở lên.
- **Sửa verifier ít có khả năng tăng điểm Dev 27**, vì verifier hiện không chặn kế hoạch chuẩn nào của 27 câu. Phần này chủ yếu giúp câu hỏi có cách diễn đạt mới.

## 3. Thay đổi cần làm trong C2.2 v0.8

Làm theo thứ tự. Sau mỗi thay đổi, chạy lại test ngoại tuyến. Chỉ gọi mô hình với v0.8 khi xong thay đổi 1–5 và 7–9. Ngoại lệ là lượt chạy mốc v0.7.1 dưới đây, cần chạy trước khi sửa.

**Chạy mốc trước khi sửa.** Lanh chạy 7B với v0.7.1 tại `95d6da9`, giữ nguyên prompt và context 6.144, trên đủ 27 câu. 18 câu mới cho biết điểm xuất phát, 9 câu cũ cho biết độ dao động.

```powershell
$env:PYTHONPATH = "src"
python scripts/run_phase4_c22_eval.py --methods C2.2 --modes repair --config configs/llm.phase4.ollama7b.json --dev-zip runs/phase4/dev-27-v1.1.zip --facts data/snapshots/v2.0/fact_financials_vn30_v2.0.csv --wide-csv data/snapshots/v2.0/fact_financials_wide_v2.0.csv --timeout 600 --out-dir runs/phase4/exp-dev27-7b-full-c22-v071
```

Cần `--timeout 600` vì câu dài có thể chạm mức 240 giây trong cấu hình. Một lần hết giờ hiện làm dừng cả lượt chạy, và điểm chỉ được ghi khi chạy xong.

| # | Thay đổi | Người | Cách kiểm |
|---|---|---|---|
| 1 | Thay hai ví dụ trùng bằng ví dụ khác chỉ tiêu và cách hỏi. Ví dụ ROA đổi thành **ví dụ 7 bước** | Lanh | Script của TV2 báo không ví dụ nào giống câu Dev từ 0,80 trở lên. Có ít nhất một ví dụ 7 bước |
| 2 | Chia lỗi verifier thành hai loại (xem dưới) | Lanh | Không chặn hẳn kế hoạch đúng nào trong bộ diễn đạt khác |
| 3 | Mở rộng cụm từ: phủ định của "bình quân", năm gốc của `pct_change`, so sánh hai ROE | Lanh | Đạt 24/24 câu đã có, rồi thử bằng câu mới của Hiền |
| 4 | Tự tách toán hạng viết gộp như `lookup [total_assets, FY2023]` thành bước tra riêng khi đủ chỉ tiêu và kỳ | Cúc | Có test. Thiếu thông tin thì vẫn báo lỗi |
| 5 | Thông báo sửa lỗi chỉ đưa một phương án. Với D401: đổi `equity_parent` thành `equity_total`, giữ bước trừ | Lanh | Xem lại lượt sửa của D401 |
| 6 | Lưu đủ các lượt thử khi câu thất bại. Hiện trường `attempts` trong trace để trống ở những câu này | Lanh | Mọi câu lỗi đều có lý do từng lượt |
| 7 | Bắt lỗi chia ngược hai ROE: khi hỏi "gấp mấy lần", "tỷ số", "chia cho", ROE nhắc trước phải ở tử số | Lanh | Bắt được kế hoạch chia ngược của D427, không chặn kế hoạch chuẩn |
| 8 | Nâng giới hạn JSON lượt trước gửi lại khi sửa lỗi từ 1.600 lên 4.000 ký tự (`_compact_prev_json` trong `pipeline.py`) | Cúc | Test với kế hoạch 13 bước của D427: JSON gửi lại còn nguyên |
| 9 | Đặt context của 7B là 8.192 token. Nếu máy không đủ bộ nhớ thì rút gọn prompt | Lanh | Ở mọi lượt gọi, token prompt cộng 1.024 không vượt context |

Thay đổi 7 cần làm cùng thay đổi 3, vì riêng thay đổi 3 làm số câu D427 bị bỏ lọt trong 24 cách hỏi của TV2 tăng từ 1 lên 3. Bản thử tạm bắt đủ 7/7 cách hỏi về D427 và không chặn nhầm kế hoạch chuẩn nào của 27 câu Dev. Quy tắc được viết sau khi đã thấy 7 câu này, nên vẫn cần kiểm bằng câu mới của Hiền.

**Gợi ý cho thay đổi 1.** "Lấy lợi nhuận gộp trừ LNST hợp nhất năm 2024 của SYN_X rồi chia cho tổng tài sản bình quân đầu và cuối năm thì được tỷ lệ bao nhiêu?" Câu này cần đúng 7 bước và vẫn dạy phép bình quân. Độ giống cao nhất với câu Dev là 0,51, và verifier chấp nhận kế hoạch đúng. Điểm Dev có thể giảm sau khi bỏ ví dụ trùng, đó là điểm sát thực tế hơn.

**Lý do của thay đổi 8 và 9.** Khi bị cắt ở 1.600 ký tự, mô hình được yêu cầu giữ phần đúng của một JSON đã mất đoạn cuối. Ước tính theo kế hoạch chuẩn, D403, D411, D414, D415 và D427 gặp trường hợp này. Gửi đủ JSON thì prompt khoảng 4.500 token, JSON hơn 1.000 token và phần trả lời 1.024 token sẽ vượt mức 6.144, nên hai thay đổi phải làm cùng nhau.

**Hai loại lỗi verifier:**

- **Lỗi chắc chắn** vẫn chặn như hiện nay: sai mã, sai cấu trúc, khác đơn vị giữa hai toán hạng, dùng bảng nhiều mã làm toán hạng.
- **Lỗi suy từ cách đặt câu** chỉ nhắc mô hình một lần: thiếu bước bình quân, kỳ không có trong câu, xung đột phạm vi ROE, chiều chia. Nếu mô hình giữ nguyên kế hoạch thì chấp nhận và ghi cờ vào log.

Cách này có thể làm tăng sai âm thầm và chưa được thử với mô hình. Nếu sai âm thầm trên 27 câu vượt 2, quay lại chặn hẳn với loại lỗi gây ra nó.

## 4. Thay đổi cần làm trong quy ước chấm GĐ4

Áp dụng cho [bản ứng viên của Linh](tv5-gd4-scoring-policy-candidate.md). Mọi thay đổi phải xong trước khi khóa và áp dụng như nhau cho B0, C2.1, C2.2. Điểm GĐ3 giữ nguyên.

| # | Vấn đề | Thay đổi | Người |
|---|---|---|---|
| 1 | Trình chạy mù ghi `pipeline` là `C2.1`, `C2.2`, còn `evaluate_phase4` đòi `C`. Trên phiên giả lập có đáp án khớp sẵn, mỗi lượt được 0/36 | Bỏ phép đổi tên trong `phase4_policy.py`, thêm test dùng đầu ra của `tv4_blind.py`. Đồng thời cho `run_phase4_c22_eval.py` ghi `C2.1` thay vì `C`, nếu không log Dev của C2.1 sẽ bị loại | Linh, Lanh |
| 2 | Câu trả lời đúng số nhưng ghi kỳ là `2023-12-31` hoặc `2023Q4` thay vì `FY2023` bị tính là sai âm thầm | Thêm trường `accepted_periods` vào Gold của câu chỉ dùng bảng cân đối và câu ROE, ROA cả năm (mục 4.1) | Hiền, Linh |
| 3 | Chưa có tiêu chí kết luận C2.2 tốt hơn C2.1 | Chốt tiêu chí ở mục 4.2 | Cả nhóm |
| 4 | Hàm chấm chưa tạo đủ bảng mà quy ước yêu cầu | Bổ sung các bảng ở mục 4.3 | Linh |
| 5 | Chưa có quy tắc cho chế độ chỉ chạy `repair` | Xong sau một lần gọi thì `first_pass` bằng kết quả cuối. Gọi thêm thì `first_pass` tính là chưa đạt | Linh |
| 6 | "Sai âm thầm" đang trùng với "trả lời sai" vì không câu Dev nào yêu cầu cảnh báo | Báo riêng "sai số" và "đúng số, sai nhãn" | Linh |
| 7 | Câu hỏi lại liệt kê thừa nhiều lựa chọn vẫn được tính đúng | Với câu xung đột ROE, chỉ nhận `roe_ttm`, `roe_total`, `roe_basis`, `period` | Linh |
| 8 | Câu `missing_data` được tính đúng mà không kiểm hệ thống thiếu đúng ô nào | Ghi ô bị thiếu vào tệp quyết định để rà, chưa tính vào điểm | Linh |
| 9 | Biên bản khóa chỉ có một ô `scorer_sha256`, trong khi bộ chấm gồm nhiều file | Lập danh sách mã băm của `scorer.py`, `warnings.py`, `models.py`, `phase3.py`, `phase4_policy.py`, `contract.py`, rồi khóa mã băm của danh sách đó | Hiền, Linh |

Thay đổi 1 và 2 đã được thử trên bản sao tạm, chưa đưa vào mã:

- **Thay đổi 1:** các lượt giả lập hợp lệ tăng từ 0/36 lên 36/36.
- **Thay đổi 2:** 18/18 nhãn tương đương được chấp nhận, trước đó là 0/18. Không nhãn kỳ sai nào lọt qua và không câu nào có lợi nhuận bị nới.

### 4.1. Nhãn kỳ

**Câu chỉ dùng bảng cân đối**

Với số dư cuối năm, `FY2023`, `2023Q4` và `2023-12-31` chỉ cùng một thời điểm. D401 cho thấy vấn đề: một bước tra `equity_parent` ra đúng từng đồng nhưng bị chấm sai vì bộ thực thi ghi `2023-12-31`. Prompt cho phép cách làm này.

- **Áp dụng cho 9 câu Dev:** D401, D402, D403, D407, D408, D409, D422, D423, D424. Trong 36 câu, Hiền và Linh xác định từng câu theo công thức Gold.
- **Không áp dụng** cho câu có lợi nhuận hoặc doanh thu. Ở đó `2024Q4` là một quý, `FY2024` là cả năm. `FY` và `TTM` chỉ được coi là một trong trường hợp ROE, ROA cả năm dưới đây.
- **Chấm lại v0.7.1** theo quy tắc mới trước khi so với v0.8, để thay đổi cách chấm không bị tính là cải thiện mô hình. Riêng B0 tăng từ 1/27 lên 2/27.

**Câu ROE, ROA cả năm** (đề xuất, chưa thử trong bộ chấm)

Hai bộ Dev đang dùng hai nhãn cho cùng kiểu câu hỏi theo năm. Vì vậy, mỗi bộ chấm sai một cách giải đúng số:

| Câu | Nhãn Gold | Tra một bước | Tính nhiều bước |
|---|---|---|---|
| D413, ROA 2023 | `FY2023` | Đúng số, sai nhãn `TTM@2023-12-31` | Đúng |
| D2R01, 03, 05, 07, 09, ROE 2024 | `TTM@2024-12-31`, `roe_ttm` | Đúng | Đúng số, sai nhãn `FY2024` và `formula` |

Prompt đang khuyên tra một bước với `roa_ttm`. Khi bỏ ví dụ ROA trùng D413, mô hình có thể chuyển sang cách này và bị tính là sai âm thầm.

- **Nhãn kỳ:** thêm cả `FY<năm>` và `TTM@<năm>-12-31` vào `accepted_periods` của 6 câu trên. Hiền và Linh xét thêm D414 và D427. Với 36 câu, đăng ký theo từng câu trước khi khóa.
- **Điều kiện:** Linh xác nhận hai nhãn dùng cùng ô nguồn, phạm vi sở hữu và phiên bản báo cáo, đúng như bản quy ước chấm yêu cầu.
- **Nhãn chỉ tiêu:** Cúc cho bộ thực thi ghi `roe_ttm`, `roe_total`, `roa_ttm` khi kế hoạch nhiều bước khớp đúng công thức danh mục, như đang làm với `net_margin`.
- **Không sửa** tệp Gold cũ của Dev 38. Ghi phần bổ sung vào tệp riêng của GĐ4.

### 4.2. Tiêu chí kết luận C2.2 tốt hơn C2.1

Đề xuất chốt ngày 22/12. **Chỉ số chính là tỷ lệ đúng số trong 30 câu có đáp án số**, chế độ `repair`, trung bình 3 seed. Các chỉ số khác là phụ và không dùng để thay kết luận.

| Kết luận được viết | Điều kiện |
|---|---|
| "C2.2 tốt hơn C2.1" | Chỉ số chính cao hơn, khoảng tin cậy 95% của mức chênh nằm hoàn toàn trên 0, và sai âm thầm không cao hơn |
| "C2.2 có xu hướng tốt hơn, chưa đủ bằng chứng" | Chỉ số chính cao hơn, sai âm thầm không cao hơn, nhưng khoảng tin cậy còn chứa 0 |
| "Chưa cho thấy C2.2 tốt hơn" | Các trường hợp còn lại, kể cả khi C2.2 đúng nhiều hơn nhưng sai âm thầm cũng nhiều hơn |

Khoảng tin cậy lấy mẫu lại theo họ câu. Mọi trường hợp đều báo số câu đổi từ sai thành đúng và từ đúng thành sai.

**Mức chênh phải lớn thì tiêu chí mới nhận ra.** Mô phỏng với 9 họ, 30 câu số và C2.1 đúng khoảng 20%:

| C2.2 đúng khoảng | Khả năng khoảng tin cậy nằm trên 0 |
|---:|---:|
| 20% (không hơn) | 4–5% |
| 30% | 17% |
| 40% | 35–36% |
| 50% | 53–63% |
| 60% | 70–80% |
| 70% | 87–94% |

Đây là ước tính với giả định về độ khó của họ câu và mỗi câu chạy một lần, dùng để hình dung cỡ mẫu. Vì vậy mức "có xu hướng" cần được định nghĩa trước khi chạy, để nhóm không phải tranh luận cách viết sau khi thấy điểm.

### 4.3. Bảng cần bổ sung

- Đúng số trong nhóm câu có đáp án số.
- Số lượt từ chối, hỏi thừa, thời gian chạy và số lần gọi mô hình.
- Khoảng tin cậy cho mức chênh về đúng số và sai âm thầm. Hiện chỉ có đúng hành vi.
- So sánh B0 với C2.2 ở chế độ `repair`. Hiện B0 chỉ được so ở `first_pass`.
- Tệp quyết định từng lượt cho `tv4_compare.py`.

### 4.4. Phần có thể đồng ý ngay

Mẫu số, dung sai, thang `pp`, đơn vị `times`, `metric` để trống cho câu ghép. Quy tắc số VND trên 2^53 không ảnh hưởng dữ liệu hiện tại, vì số lớn nhất trong Snapshot thấp hơn ngưỡng này.

## 5. Việc từng người

**Sáu việc bổ sung sau lần rà ngày 21/12.** Chi tiết nằm trong phần của từng người. Chi không có thêm việc.

| Việc | Người làm | Phối hợp |
|---|---|---|
| Chạy mốc 7B v0.7.1 trên đủ 27 câu, trước khi sửa mã | Lanh | Linh chấm lại |
| Thêm ví dụ 7 bước vào prompt | Lanh | Hiền kiểm trùng với 36 câu |
| Thống nhất nhãn FY và TTM | Hiền, Linh | Cúc sửa nhãn chỉ tiêu |
| Nâng giới hạn JSON gửi lại | Cúc | Lanh gộp vào v0.8 |
| Đặt context 8.192 | Lanh | |
| Mở danh mục và đơn vị `times` cho C2.1 | Cúc | Lanh chạy |

### Chi · TV1 · Dữ liệu

- Gửi Linh PDF của 52 báo cáo theo từng đợt, xong trong ngày 24/12. Báo cáo nào không tìm được thì ghi `source_unverified` kèm lý do.
- Xác nhận từng ô trong bảng 26 ô lệch và 4 ô thiếu, rồi đưa bản tổng hợp không chứa dữ liệu hạn chế lên `main`.
- Giữ nguyên Snapshot v2.0. Bản này thiếu nợ phải trả của cả 11 ngân hàng do ETL chưa lấy trường đó, không phải do nguồn thiếu. Nếu bổ sung, D409, D424 và các câu thiếu dữ liệu trong 36 câu phải làm lại Gold.
- Ghi hai giới hạn vào tài liệu dữ liệu: thiếu nợ ngân hàng và cách chọn mẫu VN30.

**Xong khi** mỗi ô nguồn của 36 câu có PDF hoặc lý do chưa xác minh.

### Cúc · TV2 · Bộ thực thi và đối chứng C2.1

- Đưa báo cáo diễn đạt khác và script `probe_c22_paraphrases.py` lên `main`.
- Làm thay đổi 4 và 8 ở mục 3. Bàn giao cho Lanh trước khi chạy v0.8.
- Cho bộ thực thi C2.2 ghi đúng mã ROE, ROA khi tính nhiều bước (mục 4.1), kèm test trên 5 câu ROE của Dev 38.
- Cho C2.1 đọc được `equity_total`, `nci` và trả được đơn vị `times`. Hiện D415 và D427 không thể đạt với C2.1 dù công thức đúng. Chỉ sửa trong `v21.py`, không sửa danh mục dùng chung vì GĐ3 đã khóa.
- Thay bản `artifacts/tv2/b0-1.2.zip` cũ trên máy bằng bản khớp mã băm đã khóa. Bản cũ làm một test đóng băng không đạt.
- Soạn prompt C2.1 tương đương C2.2: cùng hướng dẫn nghiệp vụ, cùng số ví dụ, cùng danh mục chỉ tiêu. Làm sau khi mã C2.1 đã nhận đủ chỉ tiêu. Lanh chỉ cần chạy.
- Thử ngoại tuyến việc chuyển câu đơn giản cho B0, câu còn lại cho C2.2. B0 đúng 38/38 câu Dev cũ nhưng sai âm thầm 9/27 câu mới, tính theo quy tắc nhãn kỳ ở mục 4.1. Bộ định tuyến phải chuyển được cả 9 câu này sang C2.2: D402, D404, D406, D407, D410, D411, D412, D417, D425.

**Xong khi** C2.1 mới chạy đúng công thức chuẩn của các câu Dev có đáp án số, gồm cả D415 và D427, và có số liệu định tuyến trên 65 câu Dev. Định tuyến chỉ vào phiên mù nếu được đăng ký như một hệ thống riêng trước khi khóa.

### Lanh · TV3 · Mô hình và verifier

- **Trước khi sửa mã:** chạy mốc 7B v0.7.1 trên đủ 27 câu theo lệnh ở mục 3. Gửi Linh log và thời gian từng câu.
- Làm thay đổi 1, 2, 3, 5, 6, 7, 9 ở mục 3, gộp thay đổi 4 và 8 của Cúc, rồi phát hành v0.8.
- Gửi Hiền ví dụ mới trong prompt để kiểm trùng trước khi phát hành.
- Chạy 7B với v0.8 trên đủ 27 câu, chế độ `repair`, ít nhất 45 phút. Chạy hai lần để đo dao động.
- Chạy C2.1 mới trên cùng 27 câu với cùng mô hình, seed và số lần gọi. Ghi thời gian mỗi câu để ước tính lịch chạy mù. Sau đó chạy cả hai trên Dev 38 với nguồn `pdf-candidate`.
- Báo sớm nếu máy không chạy được context 8.192, để nhóm rút gọn prompt.
- Gửi Linh log v0.7.1 và log Dev mới qua kênh nội bộ, vì `runs/` không nằm trong Git.
- Sửa nhận định về B0 và mức tăng 17 → 21 trong [báo cáo Dev](phase4-tv3-dev-experiments-20261220.md).

**Xong khi** có mốc v0.7.1 trên 27 câu, bảng C2.1 và C2.2 mới trên đủ 65 câu với 7B, kèm log từng lượt.

### Hiền · TV4 · Bộ câu và phiên mù

- Viết hai cách diễn đạt khác cho mỗi câu trong 27 câu Dev, tổng 54 câu, giữ nguyên đáp án. Đưa Lanh 27 câu trong ngày 23/12 để sửa, giữ 27 câu còn lại để kiểm sau khi v0.8 xong. Không xem verifier khi viết.
- Rà câu hỏi lại trong 36 câu. Câu nào nhắc thẳng "cần xác nhận" hoặc "hãy hỏi lại" thì sửa trước khi khóa và báo Linh.
- Kiểm ví dụ mới trong prompt của Lanh có trùng câu nào trong 36 câu không. Chỉ trả lời "trùng" hoặc "không trùng", không nêu nội dung câu.
- Thêm `accepted_periods` vào Gold của 27 câu Dev và 5 câu ROE của Dev 38 theo mục 4.1. Với 36 câu, chỉ thêm sau khi Linh nộp phiếu nhãn ban đầu, để hai bản nhãn vẫn độc lập. Linh kiểm lại từng câu.
- Sửa `tv4_blind.py` từ 468 xuống 252 lượt chạy theo quyết định 3. Sửa theo `tv4_compare.py` (đang cố định 216 cặp), `test_tv4_blind.py` và hướng dẫn chạy mù.
- Cho `tv4_blind.py` ghi nhận câu hết giờ là lỗi kỹ thuật rồi chạy tiếp. Hiện trình chạy không bắt lỗi này nên một câu hết giờ sẽ làm dừng phiên. Chốt mức thời gian chờ với Lanh trước khi khóa.
- Chuẩn bị khung phân tích lỗi theo bước sai đầu tiên để dùng ngay khi có log mới.

**Xong khi** có 54 câu kèm đáp án và 36 câu đã đối chiếu nhãn với Linh.

### Linh · TV5 · Bộ chấm và kiểm định

- Làm các thay đổi 1, 2, 4–9 ở mục 4. Làm thay đổi 1 và 2 trước.
- Xác nhận điều kiện dùng chung nhãn FY và TTM cho từng câu ROE, ROA (mục 4.1). Thêm test: nhãn đã đăng ký được nhận, nhãn của năm khác vẫn bị loại.
- Viết lệnh chấm GĐ4 dùng `evaluate_phase4`, xuất đủ các bảng ở mục 4.3 và đọc được cả log Dev lẫn log chạy mù.
- Cập nhật [bản quy ước chấm](tv5-gd4-scoring-policy-candidate.md) theo các thay đổi đã chốt để năm người ký.
- Chấm lại log Dev của Lanh bằng lệnh này, gồm cả v0.7.1. Báo riêng nhóm câu có đáp án số, 9 câu cơ bản, 18 câu còn lại, 7 câu trùng ví dụ và kết quả B0 trên cùng nguồn.
- Kiểm cách suy `first_pass` từ lượt `repair` đúng cho cả C2.1 và C2.2.
- Rà 36 câu với PDF của Chi và gửi phiếu nhãn ban đầu cho Hiền trước ngày 28/12.
- Tái lập trên môi trường sạch cài bằng `pip install -e ".[dev,etl]"`. Thiếu phần `etl` thì các test ETL không chạy được.

**Xong khi** một lệnh tạo được bảng điểm Dev từ log và quy ước chấm có đủ năm xác nhận.

## 6. Lịch đề xuất

| Ngày | Mốc | Điều kiện đi tiếp |
|---|---|---|
| 22/12 | Họp chốt các thay đổi ở mục 4, tiêu chí kết luận và ngưỡng dừng ở mục 7 | Ghi biên bản |
| 23–24/12 | Xong v0.8, C2.1 mới, bộ chấm đã sửa, 54 câu diễn đạt khác, đủ PDF | Test ngoại tuyến đạt. Phiên giả lập của `tv4_blind.py` chấm được từ đầu đến cuối |
| 25/12 | Chạy 7B trên Dev 27 và Dev 38. Linh rà 36 câu với PDF | Đủ log từng lượt |
| 28/12 | Kiểm bằng 27 câu diễn đạt khác chưa dùng. Hiền và Linh đối chiếu nhãn. Quyết định có khóa không | Xem mục 7 |
| 29/12 | Khóa cấu hình, Gold, bộ chấm và mã băm. Bắt đầu chạy mù | Hiền và Linh cùng xác nhận |
| 30–31/12 | Chấm, tái lập trên máy sạch, viết báo cáo | Có đủ log và biên bản |

Ngày 25/12, riêng C2.2 cần khoảng 2,6 giờ chạy máy, chưa tính C2.1. Nếu PDF của Chi chưa đủ vào 24/12, dời việc khóa, vì Linh cần thời gian rà và đối chiếu nhãn với Hiền. Không khóa Gold khi còn ô chưa có trạng thái rõ ràng.

## 7. Quyết định sau khi chạy Dev

| Kết quả của 7B với v0.8 trên 27 câu | Việc tiếp theo |
|---|---|
| Đúng từ 19 câu, sai âm thầm không quá 2, số câu đúng có đáp án số cao hơn C2.1 | Kiểm trên 27 câu diễn đạt khác chưa dùng. Nếu điểm không giảm rõ, khóa và chạy mù |
| Đúng từ 19 câu nhưng sai âm thầm trên 2 | Chưa khóa. Xem lại loại lỗi chỉ nhắc một lần ở mục 3, chuyển về chặn hẳn nếu cần, rồi chạy lại |
| Đúng từ 19 câu nhưng đúng số không cao hơn C2.1 | Chưa khóa. Rà xem điểm tăng có phải nhờ hỏi lại hoặc từ chối không, rồi nhóm quyết định |
| Đúng từ 19 câu nhưng giảm rõ khi đổi cách diễn đạt | Chưa khóa. Sửa verifier và prompt theo nhóm lỗi, soạn câu kiểm mới |
| Đúng 14–18 câu | Thêm một vòng sửa theo bước sai đầu tiên, tối đa hai ngày |
| Đúng dưới 14 câu | Dừng sửa prompt. Thử mô hình lớn hơn trên Dev, hoặc báo cáo C2.2 chưa đạt ngưỡng |

Hai lần chạy 7B cần cùng đạt ngưỡng. "Giảm rõ" được hiểu là giảm quá 2 câu và nhiều hơn mức chênh giữa hai lần chạy đó. Trước khi khóa, kiểm thêm Dev 38: nếu C2.2 đúng ít hơn hoặc sai âm thầm nhiều hơn C2.1 thì tìm nguyên nhân trước.

Báo v0.8 cạnh mốc v0.7.1, tách 9 câu cơ bản và 18 câu còn lại. Nếu điểm chỉ tăng ở 9 câu cơ bản thì chưa coi là đã xử lý được câu nhiều bước.

Mốc 14 câu là đề xuất để giới hạn thời gian. Nhóm có thể đổi mốc này và cách hiểu "giảm rõ" trong buổi họp ngày 22/12, nhưng không đổi sau khi thấy điểm. Ngưỡng 19/27 giữ nguyên.

Nếu dùng mô hình qua API bên ngoài, chỉ gửi câu Dev. Không gửi 36 câu giữ riêng ra ngoài.

## 8. Cách trình bày kết quả

- Đặt B0 cạnh C2.1 và C2.2 trong mọi bảng, trên cùng nguồn dữ liệu.
- Báo riêng Dev 27, Dev 38, 42 câu hậu kiểm và 36 câu giữ riêng. Luôn ghi số câu bên cạnh tỷ lệ.
- Ghi rõ kết quả 36 câu chỉ nói về câu mới trong 9 họ đã biết, trên 26 mã đã chọn.
- Không viết C an toàn hơn A chỉ vì ít sai âm thầm hơn. Phải nêu kèm số lượt từ chối.
- Không gộp 3 seed thành 108 câu. Với `temperature = 0`, khác biệt giữa các seed chủ yếu cho biết độ ổn định khi chạy lại.

## 9. Những việc không làm trong vòng này

- Không sửa A và B, không đổi điểm GĐ3 đã niêm phong.
- Không thêm phép toán mới. Cả 65 câu Dev đều đã tính được bằng kế hoạch chuẩn.
- Không huấn luyện lại mô hình, vì 65 câu Dev là quá ít.
- Không hạ ngưỡng 19/27 hoặc bỏ câu khó để kịp lịch.
- Không đổi quy ước chấm, Gold hoặc tiêu chí kết luận sau khi đã xem kết quả phiên mù.
