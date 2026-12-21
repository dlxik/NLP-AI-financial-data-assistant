# TV2 bàn giao vòng 2: bộ thực thi C2.2, C2.1 mới và thử định tuyến

Ngày 21/12/2026 · Cúc (TV2) gửi Lanh, Hiền, Linh · Viết trên nền `3713b9a` · Không gọi mô hình, không mở 36 câu giữ riêng

## Kết luận

- **C2.1 mới tính đúng cả 65 câu Dev khi nhận lời giải chuẩn**, gồm D415 và D427. Đây là kiểm bộ thực thi, chưa phải điểm của mô hình.
- **Thay đổi 4 và 8 đã xong**, Lanh gộp vào v0.8 được.
- **Định tuyến đưa cả 9 câu B0 sai âm thầm sang C2.2.** Trong 39 câu chuyển cho B0, không câu nào sai. Quy tắc được viết khi đã xem câu Dev, nên các số này không dùng để dự đoán kết quả trên câu mới.

## Việc cần làm

| Người | Việc |
|---|---|
| Lanh | Đặt context 8.192 (thay đổi 9) trước khi chạy v0.8. Cấu hình hiện vẫn là 6.144, không đủ cho JSON gửi lại dài hơn |
| Lanh | Chạy C2.1 mới theo lệnh ở mục 2 |
| Lanh | Khi sửa phần hướng dẫn trong prompt C2.2, báo TV2 để sửa phần tương ứng của C2.1. Ví dụ và bảng chỉ tiêu tự cập nhật theo |
| Cả nhóm | Chốt hai điểm khác nhau còn lại giữa C2.1 và C2.2 ở mục 2 trước khi so sánh |
| Cả nhóm | Quyết định có đăng ký định tuyến thành hệ thống riêng cho phiên mù không (mục 3) |

## 1. Bộ thực thi C2.2 (`c-exec-2.2-proto.2`)

**Tách toán hạng viết gộp (thay đổi 4).** Toán hạng như `lookup [total_assets, FY2023]` hoặc `total_assets FY2023` được đổi thành bước tra riêng. Nếu kế hoạch đã có đúng bước đó thì dùng lại. Khi thiếu chỉ tiêu, thiếu kỳ hoặc không xác định được một mã duy nhất, kế hoạch vẫn báo lỗi như cũ. Toán hạng đã tách được ghi ở trường `split_operands` trong trace.

**JSON gửi lại khi sửa lỗi (thay đổi 8).** Giới hạn tăng từ 1.600 lên 4.000 ký tự. Kế hoạch 13 bước của D427 được gửi lại nguyên vẹn.

**Mã ROE, ROA khi tính nhiều bước.** Bộ thực thi nhận ra công thức chuẩn từ các ô nguồn và ghi `roe_ttm`, `roe_total` hoặc `roa_ttm`. Năm câu D2R01, 03, 05, 07, 09 đều ra đúng mã.

- **Mã suy từ công thức được ưu tiên hơn mã mô hình khai.** Trước đây thì ngược lại.
- Công thức chỉ gần giống, ví dụ ROE chia vốn cuối năm thay vì vốn bình quân, thì giữ mã mô hình khai, hoặc `formula` nếu mô hình không khai.
- Nếu mô hình ghi kỳ là `FY2024` thay vì nhãn `TTM`, năm câu này chỉ còn lỗi nhãn kỳ. Lỗi đó chờ `accepted_periods` của Hiền và Linh.

## 2. C2.1 mới (`c-exec-2.1.1`, `c-prompt-2.1.1`)

C2.1 giờ đọc được `equity_total`, `nci` và trả được đơn vị `times`. Danh mục dùng chung không đổi.

| Tập | Nguồn dữ liệu | Đúng theo bộ chấm |
|---|---|---:|
| Dev 27, công thức chuẩn | Snapshot v2.0 | 27/27 |
| Dev 38, tra thẳng chỉ số | `pdf-candidate` | 38/38 |

Dev 27 gồm 23 câu có đáp án số, hai câu thiếu dữ liệu (D409, D424) và hai câu hỏi lại (D425, D426).

**Prompt** có cùng 7 câu ví dụ và cùng bảng 18 chỉ tiêu với C2.2. Phần hướng dẫn được viết lại cho dạng một công thức. Prompt dài 6.808 ký tự, C2.2 dài 11.557 ký tự, vì C2.2 phải mô tả thêm khối phân rã và từng bước.

Hai ví dụ trùng câu Dev vẫn còn trong cả hai prompt. Khi Lanh thay chúng ở C2.2, C2.1 đổi theo. Vì vậy nên chạy C2.1 sau khi thay ví dụ.

```powershell
$env:PYTHONPATH = "src"
python scripts/run_phase4_c22_eval.py --methods C2.1 --modes repair --config configs/llm.phase4.ollama7b.json --dev-zip runs/phase4/dev-27-v1.1.zip --facts data/snapshots/v2.0/fact_financials_vn30_v2.0.csv --wide-csv data/snapshots/v2.0/fact_financials_wide_v2.0.csv --timeout 600 --out-dir runs/phase4/exp-dev27-7b-c21-v211
```

**Hai điểm còn khác C2.2, cần nhóm chốt:**

1. **Mã chỉ tiêu.** Khi ghép ROE hoặc biên lợi nhuận từ ô gốc, C2.1 ghi `formula`, còn C2.2 ghi mã danh mục. Trên Dev 38, C2.1 sẽ bị chấm sai nhãn dù đúng số. TV2 đề xuất cho C2.1 dùng cùng cách suy mã.
2. **Lượt sửa lỗi.** C2.2 gửi lại JSON của lượt trước, C2.1 chỉ gửi thông báo lỗi. TV2 đề xuất cho C2.1 gửi lại JSON, nếu không thì ghi rõ đây là một phần khác biệt giữa hai hệ thống.

Ngoài ra C2.1 chỉ chặn mẫu số bằng 0. C2.2 còn chặn mẫu gần 0, vốn chủ âm và gốc tăng trưởng không dương. Điểm này không ảnh hưởng câu Dev nào.

## 3. Thử định tuyến B0 và C2.2

Bộ định tuyến chỉ chọn B0 khi mọi từ trong câu đều khớp với truy vấn mà B0 hiểu. Còn sót từ nào thì câu sang C2.2.

| Tập | Số câu | Sang B0 | B0 sai trong số đó | Sang C2.2 | Sai âm thầm của B0 đã tránh |
|---|---:|---:|---:|---:|---:|
| Dev 38 (`pdf-candidate`) | 38 | 38 | 0 | 0 | 0 |
| Dev 27 | 27 | 1 (D416) | 0 | 26 | 9 |
| **Cộng 65 câu Dev** | **65** | **39** | **0** | **26** | **9** |
| 24 cách hỏi khác của TV2 | 24 | 0 | 0 | 24 | 16 |

Chín câu đã tránh đúng bằng danh sách trong kế hoạch: D402, D404, D406, D407, D410, D411, D412, D417, D425. D401 là câu duy nhất B0 trả lời đúng nhưng vẫn sang C2.2. Cả hai kết luận dùng quy tắc nhãn kỳ ở mục 4.1 của kế hoạch.

**Giới hạn:**

- Danh sách từ được viết khi đã xem câu Dev, gồm cả các chú thích lặp lại trong Dev 38. Câu đơn giản có cách hỏi lạ nhiều khả năng sẽ sang C2.2.
- Bảng này cho biết câu đi đâu và B0 có đúng không. Nó chưa cho biết điểm của cả hệ thống, vì điểm C2.2 trên 26 câu còn lại phải chạy mô hình mới có.
- Bộ định tuyến chưa nối vào trình chạy nào. Muốn đưa vào phiên mù thì phải đăng ký như một hệ thống riêng trước khi khóa.

Chạy lại bằng `python scripts/route_phase4_offline.py`. Lệnh trả mã lỗi nếu có câu B0 sai lọt qua hoặc danh sách 9 câu thay đổi.

## 4. Gói đóng băng GĐ3

Bản `artifacts/tv2/b0-1.2.zip` cũ trên máy TV2 đã được thay bằng bản dựng lại từ mã nguồn, khớp mã băm đã khóa `1c20a9fa…cd`. File `c-1.0.zip` và `manifest.json` cũ cũng lệch nên được thay cùng lúc. Test đóng băng đã đạt. Thư mục này không nằm trong Git, nên máy khác không bị ảnh hưởng.

## 5. Kiểm thử

Toàn bộ 843 test trong `tests/` đều đạt. Phần mới nằm ở `tests/c22/test_c22_round2_tv2.py` và `tests/method_c/test_v21_equivalence.py`.
