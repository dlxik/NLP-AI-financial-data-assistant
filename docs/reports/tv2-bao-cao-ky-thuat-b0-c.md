# Báo cáo kỹ thuật: B0, C và Semantic Layer

TV2 (Cúc) · Giai đoạn 4 · Bản nháp ngày 29/12/2026, trước phiên chạy mù

## 1. Tóm tắt

- **B0 và C dùng chung một bộ thực thi.** B0 hiểu câu bằng quy tắc, C để mô hình ngôn ngữ điền một truy vấn JSON. Hai hệ thống chỉ khác nhau ở khâu hiểu câu.
- **Bản C khóa ở Giai đoạn 3 không đủ sức diễn đạt câu ghép.** Trên 27 câu Dev mới, truy vấn chuẩn viết bằng ngôn ngữ này chỉ được chấm đúng 6 câu.
- **C2.2 giải quyết phần diễn đạt nhưng chưa ổn định.** Kế hoạch chuẩn đạt 27/27. Mô hình 7B đạt 21/27 trên câu gốc và 16/27 khi đổi cách hỏi.
- **Các số trên Dev không phải kết quả cuối.** Dev đã được dùng để sửa hệ thống. Kết luận về câu mới phải chờ phiên chạy mù.

## 2. Các hệ thống

| Hệ thống | Hiểu câu | Biểu diễn trung gian | Phạm vi |
|---|---|---|---|
| **B0** `b0-1.2` | Quy tắc tiếng Việt | `Query` | Một chỉ số, một phép: tra cứu, xếp hạng hoặc lọc |
| **C** `c-1.0` (Giai đoạn 3) | Mô hình ngôn ngữ | JSON `c-query-1.0` | Như B0, thêm chênh lệch bằng tiền |
| **C2.1** (Giai đoạn 4) | Mô hình ngôn ngữ | Một công thức | Cộng, trừ, chia, trung bình nhiều ô |
| **C2.2** (Giai đoạn 4) | Mô hình ngôn ngữ | Kế hoạch nhiều bước | Như C2.1, có verifier kiểm trước khi chạy |

```
câu hỏi ─► hiểu câu (B0: quy tắc · C: mô hình) ─► truy vấn ─► bộ thực thi ─► Semantic Layer ─► số + công thức + ô nguồn
```

Mô hình không viết mã và không tự tính. Phép tính, quy tắc vốn chủ âm, mẫu số gần 0 và kỳ dữ liệu đều nằm trong Semantic Layer. Chi tiết ở [đặc tả B0](../specs/b0-dac-ta.md), [đặc tả C](../specs/phuong-phap-c.md) và [đặc tả C2.2](../specs/c22-subquery-plan-spec.md).

## 3. Kết quả

### Test Giai đoạn 3: 42 câu ghép

Mô hình `qwen2.5:3b`, ba seed, [bảng chính thức](tien-do-20261215/bao-cao-tien-do-gui-giang-vien.md).

| Hệ thống | Tỷ lệ trả lời | Đúng | Sai âm thầm |
|---|---:|---:|---:|
| B0 | 14,3% | 0% | 14,3% |
| C, sau sửa | 14,3% | 0% | 14,3% |
| A, sau sửa | 95,2% | 0% | 95,2% |

- **C sai ít hơn A chủ yếu vì từ chối nhiều hơn.** Sau sửa, C báo ngoài phạm vi ở 108/126 lượt, và 18 lượt có trả lời đều sai. Kết quả này chưa cho thấy C trả lời chính xác hơn.
- **Dữ liệu cũng góp phần.** Trong 14 câu số của mẫu chẩn đoán, tính lại đúng công thức trên Snapshot v1.0 chỉ khớp Gold ở 6 câu.

### Dev Giai đoạn 4: 27 câu mới

Snapshot v2.0, mô hình `qwen2.5:7b`, seed 11, chế độ `repair`. N = 27, trong đó 23 câu có đáp án số. B0 không dùng mô hình.

| Hệ thống | Bộ câu | Trả lời (A) | Sai trong số đã trả lời (W) | Đúng hành vi | Đúng số |
|---|---|---:|---:|---:|---:|
| B0 | Câu gốc | 11 | 9 | 2/27 | 2/23 |
| B0 `b0-1.2` đóng băng | Bộ B (đổi cách hỏi) | 9 | 8 | 1/27 | 1/23 |
| B0 `b0-1.2` đóng băng | Bộ C (đổi cách hỏi) | 9 | 8 | 1/27 | 1/23 |
| B0 `b0-1.2` đóng băng | Bộ D (đổi cách hỏi) | 10 | 7 | 3/27 | 3/23 |
| C2.1 | Câu gốc | 20 | 13 | 11/27 | 7/23 |
| C2.2 `f7a601c` | Câu gốc | 17 | 0 | 21/27 | 17/23 |
| C2.2 `f7a601c` | Bộ C (đổi cách hỏi) | 16 | 2 | 16/27 | 14/23 |

Ở bảng này, số câu sai âm thầm bằng W. TV5 đã [chấm độc lập C2.2 trên bộ C](../qa/tv5-gd4-dev-c-va-roe-period-decision-20261228.md). TV5 cũng đã [chấm độc lập B0 đóng băng trên bộ D](../qa/tv5-b0-d-dev38-independent-20261229.md), từng câu khớp với TV2. Điểm B0 đóng băng trên bộ B và C do TV2 chấm, TV5 chưa kiểm. C2.2 trên bộ D chưa có kết quả.

- **C2.2 hơn C2.1 trên câu gốc**, nhưng hai bản khác nhau cả prompt lẫn định dạng đầu ra. Đây là so sánh hai hệ thống hoàn chỉnh, chưa tách được riêng phần đóng góp của kiến trúc.
- **Đổi cách hỏi làm mất 5 câu.** C2.2 còn nhạy với cách đặt câu.
- **B0 đúng rất ít ở mọi cách hỏi:** 1 đến 3 trên 27 câu, và sai âm thầm 7 đến 9 câu.

### Dev-38: tra cứu và tỷ lệ chuẩn

B0 đúng 38/38, C2.2 `39f264d` đúng 32/38. B0 đã được tinh chỉnh trên chính tập này, nên 38/38 không cho biết B0 làm tốt đến đâu với câu mới. Nguồn số liệu và cách kiểm: [phiếu mốc đối chứng](../qa/tv2-gd4-moc-c21-b0-20261228.md).

## 4. Những câu C không biểu đạt được

TV2 thử viết truy vấn chuẩn cho 27 câu Dev mới bằng `c-query-1.0`. Cách này bỏ qua lỗi của mô hình, nên chỉ đo giới hạn của ngôn ngữ.

| Kết quả | Số câu | Câu |
|---|---:|---|
| Viết được và được chấm đúng | 6 | D401, D402, D413, D416, D425, D426 |
| Viết được, trạng thái lệch Gold | 1 | D424 |
| Không viết được | 20 | Bảng dưới |

Ở D424, thư viện trả `not_applicable` vì nợ phải trả chưa áp dụng cho ngân hàng, còn Gold ghi `missing_data`.

| Cấu trúc câu | Số câu | Câu | Ví dụ | Vì sao không viết được |
|---|---:|---|---|---|
| Ghép hai chỉ tiêu cùng kỳ | 7 | D404, D406, D407, D409, D410, D419, D422 | LNST mẹ chiếm bao nhiêu phần LNST hợp nhất? | Mỗi truy vấn chỉ có một chỉ số |
| Cộng dồn nhiều năm | 2 | D405, D412 | Tổng LNST của cổ đông không kiểm soát trong hai năm | Kỳ chỉ là một nhãn |
| Biến động của một đại lượng tự ghép | 6 | D403, D408, D411, D420, D421, D423 | Biến động nợ chiếm tỷ lệ nào trong biến động tài sản? | YoY chỉ áp dụng cho chỉ số trong danh mục |
| So sánh hai chỉ số đã suy ra | 5 | D414, D415, D417, D418, D427 | ROE toàn bộ gấp bao nhiêu lần ROE mẹ? | Kết quả của một phép không làm đầu vào cho phép khác |

**Nguyên nhân chung:** `c-query-1.0` không có bước trung gian. C2.1 và C2.2 thêm khả năng này, và kế hoạch chuẩn của cả hai đều đạt 27/27. Phần còn sai của C2.2 vì vậy nằm ở khâu mô hình lập kế hoạch và khâu kiểm kế hoạch.

Trên 58 câu Dev Giai đoạn 2, chỉ một câu không biểu đạt được: D203, hỏi phần trăm thay đổi của một tỷ lệ. Tập đó gồm chủ yếu câu một chỉ số, nên không cho thấy giới hạn ở bảng trên.

## 5. Các kiểu lỗi

**B0 bỏ sót một phần câu hỏi.** Khi nhận ra từ hai chỉ số trở lên, B0 thường từ chối đúng. Khi chỉ nhận ra một phần, B0 trả số cho phần đó mà không báo:

| Câu | B0 trả | Phần bị bỏ sót |
|---|---|---|
| D404, D406, D410, D412 | LNST hợp nhất | Phần thuộc cổ đông mẹ hoặc không kiểm soát |
| D402 | Vốn chủ cuối năm | "Tốc độ tăng" |
| D407 | Nợ phải trả | Tài sản trừ nợ |
| D411, D417 | Tăng trưởng LNST một năm | Vế so sánh còn lại |
| D425 | ROE cổ đông mẹ | Người hỏi chưa chọn phạm vi |

**C2.2 thường dừng thay vì trả số sai.** Trên bộ C có 9 ca dừng ở parser hoặc verifier, trong đó 4 ca đã có lượt đúng nội dung nhưng sai hình thức. Hai ca sai âm thầm là D415 (dùng số bình quân thay vì cuối năm) và D422 (đúng số, sai đơn vị). Phân tích từng ca ở [phiếu rà bộ C](../qa/tv2-gd4-ra-bo-c-20261228.md).

## 6. Semantic Layer và truy vết nguồn

**Nội dung gói:** 14 chỉ số chính thức, 2 chỉ số phụ, quy tắc R1–R14 và T1–T8.

| Tài liệu | Nội dung |
|---|---|
| [Danh mục chỉ số](../specs/danh-muc-chi-so-de-xuat.md) | Định nghĩa và công thức |
| [Đặc tả quy tắc](../specs/dac-ta-quy-tac-so-lieu-va-thoi-gian.md) | Số liệu khó, thời gian, bảng quy tắc và test tương ứng |
| [Báo cáo coverage](coverage-semantic-b0-v1.0.md) | Độ phủ test của bản v1.0 |
| [`semantic_schema_audit_v1.json`](../../data/reference/semantic_schema_audit_v1.json) | Danh mục dạng máy đọc, do TV1 xuất |

**Lấy công thức và ô nguồn**, chạy ở gốc repo với `PYTHONPATH=src`:

```python
import pandas as pd
from fin_assistant.etl.pilot_snapshot import load_reference_tables
from fin_assistant.etl.semantic_adapter import build_fact_store
from fin_assistant.semantic import METRICS, describe, get_metric

facts = pd.read_csv("data/snapshots/v2.0/fact_financials_vn30_v2.0.csv", low_memory=False)
store = build_fact_store(facts, load_reference_tables()[2])

r = get_metric(store, "roe_ttm", "VNM", "2023Q4", as_of="2026-12-18")
print(describe(r))                    # ROE 4 quý gần nhất (TTM) Q4/2023 của VNM: 28,84%
print(METRICS[r.metric].formula_vi)   # Σ LNST cổ đông mẹ 4 quý / VCSH cổ đông mẹ bình quân
for cell in r.inputs:                 # ba ô: LNST mẹ cả năm, vốn mẹ đầu kỳ và cuối kỳ
    print(cell.item_code, cell.period, cell.value, cell.source_ref, cell.source_report_id)
```

B0, C và C2.2 trả cùng dạng `formula` và `inputs`. Demo của TV3 đang hiển thị cả hai, kèm mã báo cáo nguồn.

**Đã kiểm ngày 28/12:**

- 860 test của Semantic Layer, B0, C, C2.2 và bộ chấm đạt, 1 test bỏ qua vì máy thiếu thư viện `fitz`.
- Cài gói vào môi trường riêng, ngoài repo: 256/257 test Semantic Layer đạt. Test còn lại cần tệp `benchmark/phase1` của repo.

**Giới hạn:**

- `load_reference_tables` đọc dữ liệu trong repo, nên không dùng được khi chỉ cài gói.
- Với ô suy ra, `source_ref` ghi phép tính thay cho tọa độ. Ví dụ, vốn cổ đông mẹ của VNM ghi `derived:equity_total - nci`. Người đọc vẫn có mã báo cáo, nhưng phải tra hai ô thành phần.

## 7. Giới hạn và việc còn lại

- **Cỡ mẫu nhỏ.** Dev có 27 câu thuộc 9 họ, và phiên mù cũng dùng 9 họ này. Kết quả không suy rộng cho loại câu khác.
- **Phiên bản B0.** Mã B0 trên `main` đã khác gói đóng băng nhưng cùng nhãn `b0-1.2`. Hai bản có cùng điểm trên câu gốc Dev-27, bộ C và Dev-38. Trên bộ B, bản `main` đúng 2/27, bản đóng băng đúng 1/27 vì không ghi chỉ số, mã và kỳ khi hỏi lại. TV2 và TV4 đã đồng ý dùng gói đóng băng nếu đưa B0 vào phiên mù ([phiếu rà](../qa/tv2-gd4-ra-ban-sua-72c7426-20261228.md)). Runner phiên mù đã được sửa để chạy B0 từ gói đóng băng và ghi hash gói vào hồ sơ khóa.
- **Mục 3 cần cập nhật** sau phiên chạy mù.
