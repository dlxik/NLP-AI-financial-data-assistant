# Chốt nội dung thuyết trình, báo cáo và video demo

Rà ngày 29/12/2026 trên `main` tại `edecf34`; mã thực nghiệm nhóm khóa là `f112091`. Tài liệu này chuẩn bị bàn giao cuối kỳ, không thay mã chạy, Gold hoặc kết quả đã khóa.

## 1. Câu chuyện nghiên cứu cần kể

**Bài toán:** trả lời câu hỏi tài chính tiếng Việt bằng con số đúng về công thức, kỳ, đơn vị và phạm vi sở hữu; biết hỏi lại khi mơ hồ và đưa được bằng chứng để kiểm tra.

**Câu hỏi nghiên cứu:** khi dùng mô hình cục bộ, biểu diễn câu hỏi bằng mã tự do, truy vấn đơn hay kế hoạch nhiều bước có kiểm tra nghiệp vụ dẫn đến những loại lỗi nào?

**Đóng góp:** kho dữ liệu và quy tắc tài chính Việt Nam; benchmark có Gold kiểm độc lập; các pipeline đối chứng; C2.2 phân rã câu hỏi và kiểm tra kế hoạch; bộ chấm phân biệt lỗi thực thi với sai âm thầm; demo xem công thức và nguồn. Nhóm sử dụng LLM có sẵn, không tuyên bố tự huấn luyện mô hình nền hay phát minh toàn bộ các kỹ thuật này.

**Kết quả chính cần người nghe nhớ:** GĐ3 cho thấy tự sửa lỗi kỹ thuật có thể làm tăng mạnh số câu trả lời sai. Sau cải tiến hệ thống, C2.2 đạt 21/27 đúng hành vi và 0 sai âm thầm trên Dev gốc; 19/27 và 2 sai âm thầm trên bộ D đổi cách hỏi. Chưa suy rộng thành hệ thống luôn đúng hoặc an toàn đầu tư.

## 2. Tình trạng đầu ra so với yêu cầu giảng viên

| Yêu cầu | Hiện có trên main/máy vừa rà | Việc cần hoàn thiện |
|---|---|---|
| GitHub, mỗi người có commit có ý nghĩa | Main có lịch sử đóng góp của cả 5 tài khoản; có báo cáo công việc TV1/TV2/TV3 và hồ sơ TV4/TV5 | Thêm bảng tên thật – tài khoản – 1 đến 2 commit đại diện; cập nhật README đang ghi trạng thái cũ |
| Một PDF LaTeX theo ACL, tối đa 10 trang | Có nguồn `overleaf_final_report` và ZIP; `main.tex` hiện dùng `report`, 12pt, bìa riêng, mục lục, danh sách bảng/hình và 6 chương | Chuyển sang template ACL hai cột và rút gọn; biên dịch, kiểm số trang thực tế. Chưa có PDF cuối kỳ xuất ra trong thư mục báo cáo được rà |
| Tối đa 20 slide, cả 5 người nói | Có bản nội dung Markdown 13 slide; PPTX/PDF tìm thấy trong thư mục báo cáo là bản tiến độ 15/12 | Dựng deck cuối 11 slide chính + tối đa 4 slide phụ; xuất PDF/PPTX; phân lời cho 5 người |
| Video sản phẩm dài 2–3 phút | Có app Streamlit và preset; chưa tìm thấy video trong thư mục báo cáo | Quay video 2:30 theo kịch bản chi tiết; lưu bản MP4 chạy offline |
| 10 phút trình bày và 5 phút hỏi đáp | Tổng thời lượng ghi trên 13 slide hiện tại là 10:15, chưa tính video | Dùng khung 9:45 dưới đây, dành 0:15 cho chuyển người/mở video |

Thông báo nêu ngày trình bày **30/12/2026, 8:30–12:30, GĐ4**. Mốc “gia hạn nộp đến hết 3/12” trong tin được cung cấp mâu thuẫn với thời điểm thông báo: nhờ lớp trưởng/giảng viên xác nhận nguyên văn ngày nộp; chưa tự đổi thành 3/1.

Theo xác nhận của nhóm trong trao đổi: **30/12 là buổi trình bày/vấn đáp; hạn nộp sản phẩm là mốc riêng**. Trước buổi trình bày ưu tiên slide, demo, số liệu và luyện nói. Việc chuyển báo cáo sang ACL có thể hoàn thiện theo hạn nộp, tiếp thu góp ý trên lớp.

## 3. Khung 11 slide trong 10 phút, có video

Chọn phương án video nằm trong 10 phút để không vượt giờ. Tổng nội dung 9:45, còn 0:15 dự phòng. Không cần mục lục hoặc slide phân công riêng; ghi tên và vai trò trên bìa hoặc slide kết.

| Slide | Nội dung duy nhất cần nói | Người | Thời gian |
|---|---|---|---:|
| 1 | Tên đề tài và câu hỏi nghiên cứu | Hiền | 0:15 |
| 2 | Một câu hỏi mơ hồ, vì sao con số có vẻ hợp lý vẫn sai | Hiền | 0:40 |
| 3 | Dữ liệu VN30, kỳ/phiên bản báo cáo, kiểm toán nguồn | Chi | 0:55 |
| 4 | Kiến trúc: B0/A/B/C1 và nền tảng dùng chung | Cúc | 0:50 |
| 5 | NLP: nhận diện thực thể, semantic parsing, structured output, selective QA | Cúc | 0:50 |
| 6 | C2.2: decomposition → JSON plan → parser/verifier → executor → phản hồi sửa | Lanh | 0:55 |
| 7 | Thiết kế so sánh, Dev/Test, Gold độc lập và giới hạn mẫu | Hiền | 0:35 |
| 8 | Phát hiện GĐ3: số câu xuất được tăng nhưng sai âm thầm cũng tăng | Linh | 0:45 |
| 9 | Bảng C2.1/B0/C2.2 trên Dev gốc và bộ D, kèm mẫu số | Linh | 1:05 |
| 10 | Video sản phẩm 2:30: hiểu câu → tính → nguồn → hỏi lại/thiếu dữ liệu | Lanh dẫn video | 2:30 |
| 11 | Kết luận, 3 giới hạn, hướng phát triển | Chi | 0:25 |
| | Tổng | Cả 5 người | **9:45** |

Nếu giữ deck 13 slide, gom phần vai trò vào slide thiết lập đánh giá, gom bốn bẫy vào ví dụ mở đầu, cắt lời giới thiệu dài; vẫn phải tính video vào thời lượng. Không đọc danh sách commit, hash, tên file hoặc toàn bộ lịch sử sửa lỗi trên sân khấu.

Lời dẫn ngắn để tập:

- **Hiền, mở đầu:** “Một trợ lý tài chính không chỉ cần đọc hiểu câu hỏi mà còn phải chọn đúng kỳ, đúng cơ sở tính và biết khi nào cần hỏi lại. Nhóm em so sánh các cách chuyển câu hỏi tiếng Việt thành phép tính để kiểm tra vấn đề này.”
- **Chi, dữ liệu:** “Nhóm dùng 26 mã đủ điều kiện trong VN30. Mỗi ô giữ mã, kỳ, phiên bản và nguồn; vì cùng năm nhưng khác báo cáo vẫn có thể khác số. Mẫu kiểm toán 100 giá trị đạt 96 ca theo hồ sơ giải trình, đây là kết quả trên mẫu chứ không phải tỷ lệ đúng toàn kho.”
- **Cúc, NLP:** “Mô hình cần nhận diện mã, kỳ, chỉ số và phạm vi sở hữu. B0 làm bằng luật; A sinh mã Pandas; B sinh mã gọi hàm ngữ nghĩa; C sinh truy vấn có cấu trúc. C2.2 thêm kế hoạch trung gian để biểu đạt câu ghép.”
- **Lanh, C2.2:** “Ví dụ lợi nhuận gộp chia cho giá vốn: phải tra doanh thu, tra lợi nhuận gộp, lấy hiệu để có giá vốn rồi mới chia. Parser kiểm cấu trúc, verifier kiểm các ràng buộc đã lập trình; khi bị chặn, mô hình nhận thông báo để sửa trong ngân sách tối đa ba lượt gọi.”
- **Hiền, đánh giá:** “Gold được tính và rà độc lập. Tập dùng phát triển tách khỏi Test. Bộ D đổi lời hỏi nhưng giữ nội dung và đáp án, để kiểm tra mô hình có phụ thuộc cách diễn đạt hay không.”
- **Linh, kết quả:** “Với 42 câu ghép GĐ3, tỷ lệ A trả được số tăng từ 23,8 lên 95,2 phần trăm, nhưng các số đó không đạt Gold và bị chấm sai âm thầm. Ở thí nghiệm Dev GĐ4, C2.2 đạt 21 trên 27 hành vi đúng và 17 trên 23 đáp án số đúng. Khi đổi cách hỏi ở bộ D, điểm còn 19 trên 27, vẫn có hai sai âm thầm. Đây là tiến bộ của cả hệ thống trong phạm vi đã đo.”
- **Chi, kết:** “Kết quả cho thấy lợi ích của biểu diễn câu hỏi bằng kế hoạch có kiểm tra và nguồn đối chiếu. Hệ thống còn hạn chế về họ câu, dữ liệu ngân hàng và độ bền diễn đạt; chưa dùng để tự động ra quyết định đầu tư.”

## 4. Bảng số liệu được phép đưa vào slide và báo cáo

| Kết quả | Cách công bố |
|---|---|
| GĐ3, Test ghép 42 câu, 3B, 3 seed | Theo bảng v1.2 đã khóa: A lần đầu 23,8% trả lời/23,8% sai âm thầm; sửa 95,2%/95,2%; cả bốn hệ thống 0% đúng toàn tập trên bộ này |
| Dev-27 gốc, 7B | B0: 2/27 hành vi, 2/23 số, 9/27 sai âm thầm. C2.1: 11/27, 7/23, 13/27. C2.2 `f112091`: 21/27, 17/23, 0/27, 6 lỗi thực thi |
| Hai lượt C2.2 cùng môi trường | Quyết định từng câu trùng nhau; chỉ là hai lượt cùng seed 11, không phải ước lượng dao động qua nhiều seed/máy |
| Bộ D, 27 câu diễn đạt mới | C2.2: 19/27 hành vi, 15/23 số, 2/27 sai âm thầm; B0 đóng băng: 3/27, 3/23, 7/27. Không trộn B0 trên main với B0 đóng băng |
| Dev-38 `pdf-candidate` | C2.2 `f112091`: 33/38, 5 sai âm thầm theo nhãn lịch sử; 38/38, 0 theo chấp nhận hai nhãn kỳ cho đúng 5 ID ROE. Công bố cả hai |
| Phiên mù 36 câu GĐ4 | Đã có biên bản khóa và 5 người phê duyệt. Main tại `edecf34` chưa có bảng điểm cuối đã xác minh; chưa được ghi số Dev thành số Test |
| Faithfulness và cặp đối lập Test GĐ3 | Faithfulness = N/A vì chưa chạy hoán đổi thực thể/giá trị; cặp đối lập = N/A vì Test không đăng ký pair_id. Có công thức/nguồn không đồng nghĩa đã đo faithfulness |

Giải thích mẫu số khi bị hỏi: hành vi đúng gồm trả số đúng hoặc hỏi lại/báo thiếu đúng Gold; 23 là số câu kỳ vọng có đáp án số trong 27 câu Dev. “Đúng số” trong bảng chấm còn yêu cầu đầu ra đúng trạng thái/đơn vị/nhãn/dung sai theo tiêu chí tương ứng; xem `numeric_full_correct` trong phiếu để không nhầm với chỉ trùng value. Định nghĩa sai âm thầm theo hợp đồng bộ chấm; không khẳng định mọi sai sót đều là sai công thức kế toán.

Giữ bốn đại lượng GĐ3 trong báo cáo: A/N (trả lời), W/A (sai trong đã trả lời; A=0 thì N/A), (A−W)/N (đúng toàn tập), S/N (sai âm thầm). Không thay “đúng toàn tập” bằng “đúng hành vi” mà bỏ giải thích.

## 5. Quay demo 2 phút 30 giây

Kịch bản thao tác, lời đọc và phụ đề chốt tại [kich-ban-quay-demo-2-phut-30-20261229.md](kich-ban-quay-demo-2-phut-30-20261229.md). Bốn preset dùng Offline JSON; nhánh gọi LLM thật được hướng dẫn riêng trong kịch bản đó.

App có thật ở `scripts/demo_m5_app.py`. Chạy từ gốc repo:

```powershell
python -m streamlit run scripts/demo_m5_app.py
```

Chọn Snapshot v2.0 cục bộ và cấu hình `configs/llm.phase4.ollama7b.json` nếu gọi LLM. Sidebar mặc định đang chọn B0 và preset cấu hình 3B, nên phải kiểm lại trước khi quay C2.2/7B. Chuẩn bị video MP4 cục bộ, không phụ thuộc mạng khi đứng lớp.

| Thời gian | Cảnh quay | Nội dung người xem cần nhận ra |
|---|---|---|
| 0:00–0:12 | Giao diện, phương pháp, Snapshot | Ghi rõ Offline JSON và kế hoạch dựng sẵn |
| 0:12–0:55 | Ca AAA giả lập, 4 bước và kết quả | Tra doanh thu và LN gộp; giá vốn = doanh thu − LN gộp; lấy LN gộp chia giá vốn, khoảng 42,86% |
| 0:55–1:30 | Ca FPT từ Snapshot thật | Kết quả khoảng 28,68%, công thức và ba ô nguồn; chỉ mở PDF khi có locator đã kiểm khớp |
| 1:30–1:55 | Ca ngân hàng mơ hồ | Hỏi chọn NII hay TOI; giữ mã và kỳ |
| 1:55–2:20 | Ca thiếu dữ liệu | Ngày hỏi trước kỳ cần dùng, báo missing_data ở Q1 |
| 2:20–2:30 | Xuất JSON | Tải hồ sơ tái lập |

Đã chạy thử dịch vụ demo không gọi LLM trên máy ngày 29/12:

- `ok_multistep_aaa`: kho giả lập, 4 bước, 2 ô đầu vào; `ratio=0.4285714286` (42,8571%). Dữ liệu AAA phục vụ giải thích phép tính; không dùng làm bằng chứng về PDF thật.
- `ok_real_fpt_roe`: Snapshot v2.0 thật 9.578 dòng/26 mã; ROE FPT `0.2868250492` (28,6825%), 3 ô đầu vào. Preset này là **một bước lookup ROE**, không phải ví dụ LLM tự sinh kế hoạch nhiều bước. Số này khác Dev-38 nguồn `pdf-candidate` do nguồn/phiên bản; không dùng hai số để so chất lượng mô hình.
- `clarify_bank_revenue`: kho giả lập SYN_BANK, `needs_clarification`, giữ SYN_BANK/FY2024.
- `missing_data_unpublished`: kho giả lập, `missing_data` do ngày hỏi trước kỳ dữ liệu cần dùng.

Bốn nút preset hiện đều gọi C2.2 **Offline JSON**. Cần nói đúng chế độ này trên video; demo khả năng hiểu tiếng Việt của LLM phải có một lần sinh kế hoạch thật hoặc phát lại log sinh kế hoạch có nhãn rõ ràng. CSV locator mặc định app trỏ tới một đường dẫn cũ không có trên máy vừa rà. Ca FPT đã trả mã báo cáo và `source_ref`, nhưng chưa xác nhận cả ba ô có locator PDF khớp; Lanh–Chi–Linh cần kiểm cảnh PDF trước khi ghi là demo truy vết đủ 5 lớp. Chưa tìm thấy video đã quay hoặc PDF/PPTX cuối kỳ trong thư mục báo cáo được rà.

## 6. Báo cáo ACL tối đa 10 trang

Dùng template chính thức: https://github.com/acl-org/acl-style-files . Mẫu ACL đặt nội dung hai cột; nguồn hiện tại `report` không phải mẫu ACL. Bỏ bìa riêng, mục lục, danh sách bảng/hình và cấu trúc chương; dùng title/authors/abstract/sections/references. Điền tên đầy đủ **Vũ Hoàng Diệu Linh**, thay chỗ “Linh” và TODO trong bản nháp.

Mục tiêu **9 trang tính cả tài liệu tham khảo**, còn dư 1 trang để dàn. Nếu giảng viên quy định cách tính khác thì theo thông báo lớp; không tự lấy ngoại lệ trang tài liệu tham khảo của hội nghị.

| Phần | Dung lượng mục tiêu | Ý cần giữ |
|---|---:|---|
| Tên, tác giả, abstract | 0,7 trang | Bài toán, phương pháp, 2 kết quả chính, phạm vi |
| Introduction | 0,8 | Vấn đề và đóng góp |
| Related work | 0,5 | Financial QA, sinh chương trình, semantic parsing/decomposition; trích công trình thực sự dùng |
| Data và benchmark | 0,9 | 26 mã, phiên bản nguồn, các bộ, kiểm độc lập và tách Test |
| Methods | 1,7 | Một sơ đồ, B0/A/B/C1/C2.1/C2.2, verifier và repair |
| Experimental setup | 0,8 | Model, seed, modes, dữ liệu, metric và Gold |
| Results | 1,4 | Một bảng GĐ3, một bảng GĐ4, hai chính sách kỳ ROE |
| Error analysis | 0,7 | Lỗi kỳ/đơn vị, giới hạn biểu đạt, dữ liệu khác phiên bản |
| Limitations, ethics, conclusion | 0,6 | Dev/Test, chưa ablation đủ, faithfulness N/A, phạm vi |
| References | 0,9 | Chỉ nguồn đã đọc và dùng |

Không cần kể chi tiết từng commit/vòng Dev, toàn bộ hồ sơ hash, hoặc so sánh sản phẩm thị trường trong 10 trang. Đưa đường dẫn repo và hồ sơ tái lập vào phần availability. Bảng phân công gọn 5 dòng có thể đặt cuối nếu còn chỗ; bằng chứng commit giữ trong repo.

Những câu trong slide/báo cáo hiện tại cần sửa khi biên tập:

1. “JSON loại bỏ hoàn toàn lỗi cú pháp” → “JSON/schema giúp ràng buộc đầu ra; mô hình vẫn có thể sinh JSON hoặc kế hoạch không hợp lệ”.
2. “Triệt tiêu sai âm thầm” → “Quan sát 0/27 trên Dev gốc; bộ D vẫn có 2/27”.
3. “Chứng minh tổng quát hóa thật” → “Đánh giá độ bền đổi cách diễn đạt trên 27 câu cùng họ/đáp án; chưa chứng minh cho câu ngoài phân phối”.
4. “A sai bản chất tài chính ở toàn bộ câu” → “Các đầu ra không đạt Gold theo tiêu chí chấm; cần phân loại lỗi nhãn, kỳ, dữ liệu, công thức”.
5. “RAG/Text-to-SQL kém hơn” → “Đây là lựa chọn thiết kế của nhóm; chưa có đối chứng trực tiếp đủ để kết luận phương pháp khác kém hơn”.
6. “GĐ4 tốt hơn GĐ3 do kiến trúc” → “Khác cả model 3B/7B, dữ liệu và bộ câu; đối chứng C2.1/C2.2 cùng cấu hình trong GĐ4 mới gần câu hỏi về kiến trúc hơn, nhưng còn khác prompt/verifier”.
7. “Sandbox cô lập hoàn toàn” → mô tả chính xác giới hạn runner và kiểm thử; không dùng thành bảo đảm bảo mật tuyệt đối.
8. “Hoàn thành đầy đủ M1–M5” → phân biệt phần xây dựng, phần kiểm định và kết quả phiên mù chưa có trên main tại thời điểm rà.

## 7. Chuẩn bị 5 phút vấn đáp

| Câu dễ bị hỏi | Ý trả lời | Người chính |
|---|---|---|
| NLP ở đâu, ngoài gọi LLM? | Nhận diện mã/kỳ/chỉ số, giải mơ hồ phạm vi, semantic parsing sang chương trình, phân rã phụ thuộc, kiểm đầu ra và hỏi lại có chọn lọc | Cúc/Lanh |
| Vì sao cần semantic layer? | Cùng tên nhưng khác định nghĩa/kỳ/ngành; cần công thức và chính sách cố định, số học tất định, truy vết ô đầu vào | Cúc |
| Verifier có học thuộc từ khóa không? | Đã lộ suy giảm ở B/C, có sửa theo nhóm lỗi; D tốt hơn nhưng còn lỗi; quy tắc vẫn có thể phụ thuộc cách diễn đạt | Lanh |
| Tại sao 21/27 nhưng chỉ 17/23? | Bốn câu kỳ vọng hỏi lại/thiếu dữ liệu; hành vi đúng gồm cả bốn hành động đó | Linh |
| 38/38 có sửa Gold cho đẹp không? | Có hai cột: 33/38 lịch sử, 38/38 khi chấp nhận hai nhãn cho đúng 5 ID có cùng kỳ tính và nguồn; quyết định được ghi hậu kiểm, công khai | Linh |
| 0% GĐ3 có nghĩa dự án thất bại? | Đó là kết quả Test của cấu hình/bộ câu cụ thể; phân tích lỗi dẫn đến thiết kế cải tiến và cho thấy tăng tỷ lệ chạy được không đồng nghĩa tăng độ đúng | Linh |
| 26 mã mà gọi VN30? | 26 mã đủ điều kiện trong rổ VN30 theo phạm vi dữ liệu; không tự nhận bao phủ đủ 30 mã | Chi |
| Hai lần giống nhau có bảo đảm ổn định? | Chỉ cùng seed/máy/cấu hình; chưa đủ ước lượng dao động theo seed hoặc phần cứng | Linh |
| Demo có thực sự gọi AI? | Nói đúng cảnh LLM sinh kế hoạch và cảnh Offline JSON/preset. Không lấy preset làm chứng cứ LLM tự hiểu câu | Lanh |
| Ai làm gì, có dùng mã có sẵn? | Phân vai và commit đại diện; nói rõ dùng Qwen/Ollama/Pandas/Streamlit và tài liệu tham khảo, phần nhóm tự xây có module/test/log đối chiếu | Cả nhóm |

Bootstrap lấy mẫu theo **họ câu** để giữ phụ thuộc giữa các câu tương tự; không coi mọi seed/job như mẫu độc lập. Chỉ đưa khoảng tin cậy đã tính từ đúng bảng và chính sách chấm. Có sẵn log không có nghĩa có kết quả faithfulness.

## 8. Giao việc trước buổi trình bày và theo hạn nộp

- **Hiền:** chốt thông tin nộp bài với lớp; đối chiếu bảng benchmark, trạng thái phiên mù; nếu bảng điểm cuối chưa có thì giữ đúng trạng thái trong abstract/slide. Không mở Test để quay demo.
- **Cúc:** rút phần methods thành một sơ đồ + một ví dụ có 4 bước; kiểm ngôn ngữ quy tắc, tỷ lệ/điểm phần trăm và giới hạn verifier; rà các phát biểu tuyệt đối.
- **Lanh:** dựng deck theo thời lượng, quay 2:30; kiểm Snapshot thật, chế độ LLM/Offline JSON, locator và mở PDF; xuất MP4 chạy offline; cập nhật hướng dẫn demo trên README.
- **Chi:** rút phần dữ liệu, chọn một PDF công khai/ô đã xác minh để quay, đối chiếu đúng phiên bản; rà trích dẫn nguồn và giải thích số 26/30.
- **Linh:** trước buổi trình bày khóa bảng số theo mẫu số, rà hai cột ROE, giới hạn thống kê/faithfulness và so số liệu slide–video; giữ bằng chứng commit TV5. Khi chốt báo cáo theo hạn nộp, kiểm PDF ACL tối đa 10 trang và đối chiếu với số đã trình bày.

Phân một người ghép file cuối (đề xuất Hiền phụ trách nội dung/LaTeX, Lanh phụ trách slide/video), các thành viên chỉ sửa phần mình trong lượt rà. Tổng duyệt 1 lần bấm giờ 10 phút, 1 lần hỏi đáp chéo 5 phút; lưu bản PDF slide và MP4 trên ít nhất hai máy. Cần đủ bốn đầu ra riêng: link GitHub, PDF ACL, slide cuối, video demo.

## Nguồn đã đối chiếu

- `docs/qa/tv5-gd4-f112091-independent-check-20261229.md`: bảng kết quả mã chạy chốt.
- `docs/qa/phase4-blind-gate-decision-20261229.md`: hồ sơ khóa và 5 xác nhận; không phải bảng kết quả Test cuối.
- `docs/reports/tien-do-20261215/bao-cao-tien-do-gui-giang-vien.md`: bảng GĐ3 v1.2 và giới hạn thống kê.
- `docs/reports/slide-bao-cao-cuoi-ky-vn30.md`: nội dung slide nháp và các câu cần biên tập.
- `docs/reports/overleaf_final_report/main.tex`, `chapters/`: báo cáo dài hiện tại và phát hiện chưa đúng ACL.
- `scripts/demo_m5_app.py`, `src/fin_assistant/c22/demo_service.py`: chế độ vận hành thực tế; bốn preset đã chạy thử bằng dịch vụ ngày 29/12, chưa kiểm giao diện bằng trình duyệt và chưa xác minh ca nguồn PDF đầu-cuối.
- ACL official style/format: https://github.com/acl-org/acl-style-files và https://github.com/acl-org/acl-style-files/blob/master/formatting.md .
