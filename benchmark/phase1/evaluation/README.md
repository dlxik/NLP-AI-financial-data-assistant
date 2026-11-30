# Bản xuất Gold cho bộ chấm TV5 — dự thảo tích hợp

Ngày: 29/11/2026. `gold.json` xuất từ 30 câu/Gold đã duyệt của Hiền; không phải kết quả dự đoán của B0/LLM. `conversion.json` ghi hash nội dung nguồn và các ánh xạ. **Cập nhật 30/11/2026:** bộ mã FPT, HPG, VNM, VCB, CTG đã được Chi/TV1 và Cúc/TV2 chốt làm bộ pilot chung; TV1 đã [bàn giao 27 ô + 5 PDF đã kiểm hash](../../../docs/data/tv1_pilot_handoff.md). Bản xuất dưới đây vẫn là dự thảo, chưa phải hợp đồng đóng băng.

## Tạo và kiểm tra

```powershell
node benchmark/phase1/export-evaluation.mjs
node --test benchmark/phase1/export-evaluation.test.mjs
node benchmark/phase1/validate.mjs --require-pdfs
```

Đã chạy: 6/6 test adapter đạt; kiểm tra Gold gốc đạt, 5/5 hash PDF khớp. Máy thực hiện chưa có Python trong PATH nên chưa chạy `GoldCase.from_dict` hoặc bộ chấm Python với bản xuất này. Không coi kiểm tra Node là kết quả đánh giá hệ thống.

Trên môi trường Python đã cài dự án (`pip install -e .`), Linh có thể kiểm tra tải:

```powershell
python -c "from fin_assistant.evaluation.io import load_gold; print(len(load_gold('benchmark/phase1/evaluation/gold.json')))"
python scripts/score_results.py --gold benchmark/phase1/evaluation/gold.json --pred predictions.jsonl --output pilot_scores.json
```

`predictions.jsonl` phải là đầu ra thật đã chuẩn hóa của runner, không lấy Gold làm dự đoán để báo độ chính xác.

## Ánh xạ đã thực hiện

| TV4 | GoldCase TV5 |
|---|---|
| `answer` | `ok`, `single` hoặc `table` |
| `clarify` | `needs_clarification`, `action` |
| `empty` | `empty_valid`, `table`, `rows=[]` |
| `missing_data` | `missing_data`, `action` |
| `pct` | `ratio`, giá trị chia 100 |
| Dung sai 0,0001 điểm phần trăm | `abs_tol=0.000001`, `rel_tol=0` |
| Tiền VND | Giữ VND, `abs_tol=1`, `rel_tol=0` |
| `BANK_REVENUE_UNDEFINED` | `bank_no_net_revenue` |
| `MISSING_OPENING_EQUITY` | `missing_input` |
| Họ câu | `family` |

Giữ `roe_total` (tổng LNST / tổng VCSH) khác `roe_ttm` (LNST/VCSH cổ đông mẹ) của TV2; từ 30/11/2026 cả hai cùng có trong danh mục TV2, `roe_total` đánh dấu `official=False`. Giữ kỳ `FY2024`, `9M2024`, `TTM@2024-12-31`: không ánh xạ tất cả thành quý IV vì sẽ làm mất phân biệt quý/lũy kế/TTM. TV3/TV5 cần chốt cách biểu diễn các kỳ đó khi nối B0. Adapter báo lỗi với đơn vị/mã cảnh báo chưa biết thay vì bỏ qua.

## Những điểm cần Linh/Lanh chốt

- Candidate token cho câu hỏi lại hiện là đề xuất: `net_interest_income`, `total_operating_income`; `2024Q4`, `FY2024`; `absolute_VND`, `relative_ratio`; `period`, `roe_basis`. Với P22, hai token cuối chỉ biểu diễn hai chiều còn thiếu, không phải hai lựa chọn loại trừ nhau. Bộ chấm hiện chỉ kiểm tra tập token, chưa chấm được chất lượng câu hỏi lại.
- P28 dùng kỳ thiếu `2023-12-31` ở GoldCase để định vị warning; kỳ truy vấn vẫn là TTM cuối 2024 trong câu gốc. Nếu contract yêu cầu period cấp câu luôn là kỳ truy vấn, TV5 cần tách expected warning period thành trường riêng trước khi thay ánh xạ.
- Schema GoldCase hiện không bắt buộc khớp `item_code` của warning và không mang toàn bộ ô nguồn. Việc xuất `missing_input` chưa đủ chứng minh cảnh báo nêu đúng trường vốn đầu kỳ; vẫn phải đọc `pilot_gold.json` và kiểm tra nội dung đầu ra.
- P25/P26 giữ `single` như Gold nguồn; B0 có thể xuất bảng một dòng, cần chốt quy ước hoặc adapter B0 trước khi chấm.
- Nguồn ô, công thức và diễn giải nằm ở Gold gốc. Bản xuất chỉ phục vụ bộ chấm; không thay thế bộ truy vết.
- Đây là nối định dạng có thể thử nghiệm, **chưa phải hợp đồng nhóm đã đóng băng**, chưa giải quyết bất đồng mã pilot/ROE và chưa phải nghiệm thu TV5.
