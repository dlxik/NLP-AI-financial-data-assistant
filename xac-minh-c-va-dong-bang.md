# Xác minh C và bản đóng băng GĐ3

## C first_pass

Trong 126 lượt C first_pass có 108 lượt lỗi. Cả 108 lượt đều có `error_type=c_language_error`; không có lượt `json_parse_error`.

| Category đầu thông báo | Số lượt |
|---|---:|
| malformed | 25 |
| period_outside_language | 50 |
| custom_arithmetic | 33 |
| Tổng | 108 |

Thống kê được nối theo job giữa session và detail log, chỉ dùng lỗi cuối mỗi lượt.

## Số lần gọi LLM của C repair

| Tổng số lần gọi | Số lượt |
|---|---:|
| 1 | 18 |
| 2 | 105 |
| 3 | 3 |
| Tổng | 126 |

Cả 126 lượt repair không có `error_type` cuối. Bộ chấm của Linh sẽ đánh giá tính đúng của đầu ra.

## Đối chiếu mã B0/C trong container

Kết quả `freeze_tv2.py --check`: **đạt, exit code 0**, thông báo mã nguồn khớp bản đóng băng. Kiểm tra chạy ngày 13/12/2026 trong container `hien-phase3-blind-1212` đã dùng cho Test, image `sha256:2b3d7c0c50d8a53346fbf2a3be13ed1370cffd8177c780dbdc4ae00b540e60e5`.

Container có root filesystem chỉ đọc. Để chạy kiểm tra, script `scripts/freeze_tv2.py` được truyền nguyên văn qua stdin với đường dẫn script ảo `/app/scripts/freeze_tv2.py`. Ba tệp artifact và manifest được sao chép vào `/output/freeze-check`, rồi truyền `--check --out /output/freeze-check`. Script dùng mã nguồn và thư viện trong container gốc. Sau kiểm tra container đã được dừng.

- B0 ZIP SHA-256: `1c20a9fa3ddb5aeffafef48dacb9d32dd828d33e94be6c3fb774f0bda55488cd`.
- C ZIP SHA-256: `437fb8c1544681aac3bec3e326594747fa07f37fee2b67b869a46630f7b2eb6b`.
- Gói session ZIP SHA-256: `d3ea5d4a43157a7ba5143beb410cf78880f09eb95a83e7d34504eae0622fd61a`.

## Bối cảnh báo cáo

### Bổ sung sau xác nhận của Cúc

TV4 tính SHA-256 trực tiếp trên hai tệp trong `runs/phase3-ops-1212/output/freeze-check/`, tương ứng với `/output/freeze-check` trong container. Cả hai khớp đầy đủ với hash B0 và C ghi ở trên và trong manifest đã duyệt. Kết hợp với kết quả `--check` đạt trong container gốc, bước đối chiếu nguồn và artifact B0/C đã hoàn tất.

Đếm trường `output.details.c_outcome` của 126 lượt C repair sau khi xác minh hash log thu được:

| c_outcome | Lượt |
|---|---:|
| expressed | 18 |
| clarify | 0 |
| unsupported:period_outside_language | 54 |
| unsupported:custom_arithmetic | 33 |
| unsupported:multi_metric | 15 |
| unsupported:operation_outside_language | 6 |

Tổng cộng 108 lượt trả unsupported. Theo đính chính của Cúc, chỉ nhánh query thực hiện truy vấn dữ liệu. Chỉ số expressed phản ánh khả năng biểu đạt, còn độ đúng do TV5 chấm với Gold.

Khi ghép trực tiếp theo câu và seed, nội dung phản hồi thô đầu tiên trùng nguyên văn ở 125/126 cặp first_pass và repair. Một cặp khác văn bản. Số đếm thành công trùng nhau giữa hai chế độ chưa đủ để kết luận mọi phản hồi đều tất định.

Cúc xác nhận giữ bản đóng băng và đồng ý để Linh chấm, chạy Bootstrap trên session hiện có. Việc rà quy ước metric và answer_type với TV5 vẫn cần được ghi nhận khi diễn giải điểm.

Theo xác nhận của Lanh và Cúc, nhóm giữ nguyên bản đóng băng và kết quả Test. Cần báo cáo C first_pass và repair riêng. Bản C đã khóa có ép schema Ollama và `/api/chat` với `num_ctx=8192`; trước khi khóa, C chưa chạy đầu-cuối với qwen2.5:3b trong chế độ ép schema, sau đó được thử trên 38 câu Dev với prompt C giữ nguyên.

Các khoảng trống giao diện prompt B được nhóm ghi nhận cho phân tích GĐ4 gồm quy ước kỳ `YYYYQn` và transform `ytd` cho cả năm, ví dụ có `FY2024`, danh sách transform thiếu `ytd_yoy_pp` dù ví dụ có dùng, và chưa mô tả rõ trường `.value`/`.status` của MetricResult khi tính nhiều bước. Sáu lượt SyntaxError của A/B được AST gán nhãn `security_violation`.
