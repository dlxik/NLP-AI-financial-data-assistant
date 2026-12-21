# Đối chiếu dự án với hai bài báo và rà lại cách so sánh

Ngày 21/12/2026 · TV2 gửi Chi, Lanh, Hiền, Linh · Rà trên `main` tại `76fbf07`, cập nhật điểm C2.2 v0.7.1 tại `95d6da9` · Không gọi mô hình, không mở 36 câu giữ riêng

## Kết luận

**Hướng kiến trúc của nhóm phù hợp với hai bài báo, nhưng một số nhận định so sánh trong báo cáo chưa đủ căn cứ.** Quan trọng nhất:

- **B0 đúng 38/38 câu Dev cũ** khi dùng bảng nguồn khớp Gold. Trên cùng bảng `legacy`, C2.2 với qwen2.5:3b đúng 27/38 ở bản v0.7. 14 câu "sai âm thầm" của B0 trong báo cáo trước là do lệch phiên bản dữ liệu.
- **Chưa thể kết luận kiến trúc C2.2 tốt hơn C2.1**, vì prompt của hai bản chênh nhau quá nhiều.
- **Cần rà các câu hỏi lại trước khi khóa 36 câu**, vì hai câu tương ứng trên Dev đã gợi ý sẵn đáp án.

Điểm GĐ3 đã niêm phong giữ nguyên. Tài liệu này chỉ đề nghị sửa cách diễn giải và bổ sung đối chứng.

## Việc cần làm

| Người | Việc | Thời điểm |
|---|---|---|
| Hiền | Kiểm tra câu hỏi lại trong 36 câu có gợi ý sẵn hành động như D425, D426 không (mục 2.5) | Trước khi khóa |
| Lanh | Chạy lại C2.1 với prompt tương đương C2.2 (mục 2.2) | Trước khi so C2.1 với C2.2 |
| Lanh | Sửa nhận định về B0 và mức tăng 17 → 21 trong báo cáo Dev (mục 2.1, 2.3) | Sớm nhất có thể |
| Lanh | Thay hai ví dụ trùng câu Dev trong prompt v0.7 (mục 2.4) | Trước lần chạy Dev tiếp theo |
| Lanh, Cúc | Rà các cụm từ trong verifier trùng câu Dev (mục 2.4) | Trước khi khóa cấu hình |
| Linh | Thêm B0 vào mọi bảng so sánh trên cùng nguồn; ghi phạm vi kết luận theo 9 họ (mục 2.1, 2.4) | Trước khi báo điểm |
| Chi | Ghi giới hạn chọn mẫu VN30 vào tài liệu dữ liệu (mục 2.7) | Trước báo cáo cuối |
| Cả nhóm | Thống nhất cách viết về độ an toàn của C ở GĐ3 (mục 2.6) | Trước báo cáo cuối |

## 1. Hai bài báo liên quan đến dự án thế nào

| Bài | Điểm phù hợp với dự án | Giới hạn khi trích dẫn |
|---|---|---|
| Khan, Li, Cao (2025). *Bridging Finance and AI: A Comprehensive Survey of Large Language Models in Financial Applications.* [DOI 10.21203/rs.3.rs-6614220/v1](https://doi.org/10.21203/rs.3.rs-6614220/v1) | Nêu việc ghép LLM với công cụ và CSDL giúp tăng độ đúng ở tác vụ cần số liệu. Nêu nhu cầu về benchmark đa ngữ, có mốc thời gian. | Preprint, không có thí nghiệm mới. Phần chữ mục 5.3 nói mô hình chuyên tài chính thường ngang hoặc hơn GPT-4, còn chú thích Hình 3 ghi GPT-4 dẫn đầu mọi tiêu chí. Không nên trích riêng một vế. |
| Chen và cộng sự (2025). *MAO-ARAG: Multi-Agent Orchestration for Adaptive Retrieval-Augmented Generation.* [arXiv:2508.01005](https://arxiv.org/abs/2508.01005) | Tách lập kế hoạch khỏi thực thi, chia câu hỏi thành câu con, chọn quy trình theo từng câu. Gần với cách làm của C2.2. | Preprint. Truy xuất văn bản Wikipedia và chấm F1, không có tài chính, tiếng Việt hay CSDL có cấu trúc. |

**Gợi ý từ MAO-ARAG về cỡ mô hình.** Bộ lập kế hoạch của họ là Qwen2.5-7B. F1 trung bình là 44,38 khi chưa huấn luyện và 52,91 sau huấn luyện bằng 7.200 cặp hỏi đáp. Họ không huấn luyện trực tiếp được bản 0,5B và 1,5B vì khả năng làm theo chỉ dẫn hạn chế, nhưng chưng cất từ bản 7B đã huấn luyện thì được. Điều này ủng hộ việc thử 7B trở lên cho C2.2, chưa chứng minh rằng 3B không đủ. Nhóm có 65 câu Dev nên chưa thể lặp lại cách huấn luyện đó.

**Hai bài không chứng minh tính mới của dự án.** Phần này vẫn dựa vào đối chiếu với ViNumQA và FinStat2SQL trong [tổng quan tài liệu](../research/tong-quan-tai-lieu.md).

## 2. Những điểm cần rà

### 2.1. B0 và C2.2 trên 38 câu Dev cũ

TV2 đã chạy lại B0 ngày 21/12 trên ba nguồn. Điểm C2.2 lấy từ [báo cáo Dev của Lanh](phase4-tv3-dev-experiments-20261220.md), chế độ `repair`, qwen2.5:3b, seed 11.

| Nguồn | B0 đúng | B0 sai âm thầm | C2.2 đúng | C2.2 sai âm thầm |
|---|---:|---:|---:|---:|
| Snapshot v2.0 | 24/38 | 14 | 17/38 (prompt v0.4) | 4 |
| `legacy` | **38/38** | **0** | 21/38 (prompt v0.5) | 6 |
| `legacy` | **38/38** | **0** | 27/38 (prompt v0.7) | 4 |
| `pdf-candidate` + Gold đính chính | **38/38** | **0** | Chưa chạy | Chưa chạy |

14 câu B0 trượt trên Snapshot trùng hoàn toàn với 14 câu lệch dữ liệu trong [đối chiếu của Hiền](tv4-dev38-hpg-20261220.md). Vì vậy câu "4 sai âm thầm so với 14 của B0" không cho thấy C2.2 an toàn hơn B0.

B0 đã được tinh chỉnh trên chính 38 câu này nên 38/38 cũng không nói lên khả năng với câu mới. Trên 27 câu Dev mới, B0 chỉ đúng 1/27. Kết luận hợp lý là B0 đủ cho câu tra cứu và tỷ lệ chuẩn, còn câu ghép cần C2.2.

### 2.2. C2.1 và C2.2 chưa có prompt tương đương

| | C2.1 | C2.2 (v0.4) |
|---|---|---|
| Token prompt trung bình mỗi câu, Dev 27, lần đầu | 598 | 4.486 |
| Ví dụ hoàn chỉnh từ câu hỏi đến JSON | Không | 6 |
| `equity_total`, `nci` trong danh mục | Không | Có |
| Đúng trên Dev 27, lần đầu | 0/27 | 5/27 |

Chênh lệch điểm có thể đến từ kiến trúc, prompt hoặc danh mục chỉ tiêu. Đề nghị cho C2.1 cùng hướng dẫn nghiệp vụ, số ví dụ và danh mục, rồi chạy lại trên cùng nguồn. Nếu không kịp, ghi rõ rằng phép so sánh là giữa **hai hệ thống hoàn chỉnh**, không phải giữa hai kiến trúc.

### 2.3. Mức tăng 17 → 21 của C2.2 không phải phép so trước–sau

Lần 17/38 chạy trên Snapshot v2.0, lần 21/38 chạy trên `legacy`. Bộ thực thi và prompt cũng đổi cùng lúc. Muốn đo tác dụng của bản sửa cần chạy cả hai phiên bản trên cùng một bảng nguồn. Từ v0.5 đến v0.7, Lanh đã so trên cùng bảng `legacy` nên không còn vấn đề này.

### 2.4. Dấu hiệu khớp quá sát câu Dev

[verifier.py](../../src/fin_assistant/c22/verifier.py) có các cụm trùng nguyên văn câu Dev sau khi bỏ dấu:

| Cụm trong verifier | Câu Dev |
|---|---|
| "muốn cả hai phạm vi" | D427 |
| "cao hơn mức tăng trưởng" | D417 |
| "mỗi năm so với năm liền trước" | D417 |

Sửa theo lỗi trên Dev là bình thường, nhưng điểm Dev vì thế có thể lạc quan. TV2 đã thử v0.7.1 với cách diễn đạt khác: verifier chặn nhầm 10/24 kế hoạch đúng, và hai ví dụ trong prompt v0.7 gần như trùng D413 cùng 6 câu nợ/vốn của Dev 38. Xem [kết quả chi tiết](tv2-gd4-c22-dien-dat-khac-20261221.md).

36 câu giữ riêng thuộc cùng 9 họ với Dev mới, nên kết quả chỉ cho biết khả năng với câu mới **trong các họ đã biết**, không phải với họ mới.

### 2.5. Câu hỏi lại trên Dev gợi ý sẵn đáp án

- D425 kết thúc bằng "Cần xác nhận gì trước khi tính?".
- D426 viết "Hãy hỏi lại nếu hai cách cho nghĩa khác nhau."

Hai câu này gần như yêu cầu hỏi lại, nên điểm 2/2 chưa đo được khả năng tự phát hiện mơ hồ. Nên thêm câu chỉ chứa mâu thuẫn mà không nhắc đến việc xác nhận. TV2 chưa xem 36 câu giữ riêng nên không biết chúng có gặp vấn đề này không.

### 2.6. Độ an toàn của C ở GĐ3

[Slide 13](../../slide-15-trang-bao-cao-tien-do.md#slide-13) dùng mức sai âm thầm 14,3% của C so với 95,2% của A để ủng hộ kiến trúc C. Cần nêu kèm:

- Sau sửa, C báo ngoài phạm vi 108/126 lượt. Cả 18 lượt có trả lời đều sai.
- Cả 14 câu số trong mẫu chẩn đoán đều nằm ngoài khả năng biểu đạt của `c-query-1.0`.
- B0 cũng có mức sai âm thầm 14,3%.

**Cách viết đề xuất:** "Trên 42 câu ghép, C ít trả số sai hơn A chủ yếu vì từ chối nhiều hơn. Kết quả chưa cho thấy C trả lời chính xác hơn."

### 2.7. Giới hạn chọn mẫu VN30

Snapshot dùng danh mục VN30 chốt ngày 27/11/2026 cho dữ liệu từ năm 2020. Các công ty từng thuộc VN30 nhưng đã rời rổ không có mặt. Bài khảo sát xếp đây vào nhóm thiên lệch cần lưu ý (survivorship bias). Ảnh hưởng với bài toán hỏi đáp nhỏ hơn so với dự báo, nhưng báo cáo nên ghi rõ kết quả áp dụng cho 26 mã đã chọn.

## 3. Đề xuất thử thêm: định tuyến theo độ khó

MAO-ARAG chọn quy trình đơn giản cho câu dễ và quy trình nhiều bước cho câu khó. Kết quả của nhóm cũng gợi ý hướng này: B0 làm tốt câu tra cứu, còn C2.2 với mô hình 3B hay tách thừa bước ở câu tỷ lệ có sẵn.

Bản thử tối thiểu: câu nào B0 hiểu trọn vẹn thì dùng B0, các câu còn lại chuyển sang C2.2. Rủi ro chính là B0 nhận nhầm câu ghép: trên Dev 27, B0 có 10 câu sai âm thầm. Vì vậy cần đo riêng bước định tuyến và đăng ký nó như một hệ thống mới trước khi chạy mù.

## Chạy lại điểm B0

Chạy từ gốc repo, dùng thư mục kết quả mới cho mỗi lần. Lệnh cuối cần Snapshot v2.0 nội bộ.

```powershell
$env:PYTHONPATH = "src"
python scripts/run_phase4_c22_eval.py --methods B0 --dev38-source legacy --out-dir runs/phase4/b0-legacy-check
python scripts/run_phase4_c22_eval.py --methods B0 --dev38-source pdf-candidate --out-dir runs/phase4/b0-pdf-check
python scripts/run_phase4_c22_eval.py --methods B0 --dev38-source snapshot --facts data/snapshots/v2.0/fact_financials_vn30_v2.0.csv --wide-csv data/snapshots/v2.0/fact_financials_wide_v2.0.csv --out-dir runs/phase4/b0-snapshot-check
```
