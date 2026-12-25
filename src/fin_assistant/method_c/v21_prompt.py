"""Prompt của C2.1, soạn tương đương prompt C2.2 để đối chứng công bằng.

Danh mục chỉ tiêu và ví dụ lấy thẳng từ :mod:`fin_assistant.c22.prompt`: cùng câu hỏi, cùng số ví dụ, chỉ đổi lời giải
từ kế hoạch nhiều bước sang một công thức. Đổi ví dụ của C2.2 thì ví dụ của C2.1 đổi theo. Phần hướng dẫn nghiệp vụ
viết tay, nên khi sửa hướng dẫn trong prompt C2.2 phải sửa cả ở đây.
"""

from __future__ import annotations

import json
from typing import Any

from ..c22.prompt import _EXAMPLES as C22_EXAMPLES
from ..c22.prompt import _catalog_table
from ..semantic.api import UNIVERSES
from .language import CLARIFY_TOKENS, UNSUPPORTED_CATEGORIES

_QUERY_KEYS = ("op", "metric", "tickers", "universe", "period", "change", "change_unit", "order", "top_n", "cmp", "threshold")
_ACTION_KEYS = ("kind", "metric", "category", "tickers", "period", "candidates", "reason")
_SYMBOLS = {"add": "+", "subtract": "-", "diff_pp": "-", "multiply": "*", "divide": "/"}


def plan_to_request(answer: dict[str, Any]) -> dict[str, Any]:
    """Đổi lời giải ``c-query-2.2`` sang JSON ``c-query-2.1`` cùng phép tính."""
    plan = answer["plan"]
    if plan["kind"] != "plan":
        return {k: plan[k] for k in _ACTION_KEYS if plan.get(k) is not None}
    steps = {s["step_id"]: s for s in plan["steps"]}
    final = steps[plan["output_step"]]
    if "operands" not in final:
        return {"kind": "query"} | {k: final[k] for k in _QUERY_KEYS if final.get(k) is not None}

    lookups = [s for s in plan["steps"] if "operands" not in s]
    if any(s["op"] != "lookup" or s.get("change") for s in lookups):
        raise ValueError("C2.1 chỉ ghép được các bước lookup không kèm change")
    periods = [s["period"] for s in lookups]
    period = plan["output_period"] if plan.get("output_period") in periods else periods[0]

    def text(step: dict[str, Any]) -> str:
        if "operands" not in step:
            return step["metric"] if step["period"] == period else f"{step['metric']}@{step['period']}"
        left, right = (text(steps[sid]) for sid in step["operands"])
        if step["op"] == "avg":
            return f"avg({left}, {right})"
        if step["op"] == "pct_change":
            return f"(({left} - {right}) / {right})"
        return f"({left} {_SYMBOLS[step['op']]} {right})"

    formula = text(final)
    if final["op"] != "avg":
        formula = formula[1:-1]
    return {"kind": "formula", "ticker": lookups[0]["tickers"][0], "period": period, "formula": formula,
            "unit": plan["output_unit"]}


EXAMPLES: list[tuple[str, dict[str, Any]]] = [(q, plan_to_request(answer)) for q, answer in C22_EXAMPLES]

PROMPT = f"""Bạn là bộ lập truy vấn tài chính VN30 theo ngôn ngữ c-query-2.1.
Trả về DUY NHẤT một JSON object hợp lệ. Không viết mã Python, không bịa số.

## Đọc câu hỏi
- Mã chứng khoán viết hoa đúng như trong câu.
- Phạm vi sở hữu: cổ đông mẹ (mặc định của ROE nếu câu không nói khác) hoặc toàn tập đoàn (gồm CĐKKS).
- Đơn vị cần trả: `VND` | `ratio` | `pp` | `times`.

## Chọn một trong các `kind`
1. `kind="query"`: một lần tra cứu từ Semantic Layer. `op` là `lookup`, `rank` hoặc `screen`; dùng đúng mã chỉ số trong bảng dưới, truyền `tickers` (hoặc `universe` thuộc {list(UNIVERSES)}) và `period`.
   - Với `rank`: thêm `order` (`desc`|`asc`), `top_n`. Với `screen`: thêm `cmp` (`>`|`>=`|`<`|`<=`), `threshold`. Có thể kèm `change` (`yoy`|`qoq`), `change_unit` (`pct`|`pp`|`vnd`).
   - Chỉ số có sẵn trong bảng (`gross_margin`, `net_margin`, `roe_ttm`, `roa_ttm`, `liabilities_to_equity`) nếu đề không đổi công thức chuẩn thì **ưu tiên `query` trực tiếp**.
   - Lọc rồi xếp hạng theo cùng chỉ số: dùng `kind="screen_rank"`.
2. `kind="formula"`: phép tính nhiều bước trên một mã, gồm `ticker`, `period`, `formula`, `unit`.
   - `formula` chỉ gồm mã chỉ số, `+`, `-`, `*`, `/`, dấu ngoặc và `avg(x, y)`. KHÔNG đặt số thô vào công thức. Dấu ngoặc quyết định thứ tự tính.
   - Mỗi chỉ số mặc định dùng `period`. Kỳ khác ghi `chỉ_số@kỳ`, vd `net_revenue - net_revenue@FY2023`.
   - Giữ đúng thứ tự: "A trừ B" là `A - B`; "A chia cho B", "A trên B" là `A / B`. Tăng trưởng viết `(x - x@kỳ_gốc) / x@kỳ_gốc`, không viết `x / x@kỳ_gốc - 1`.
   - "điểm phần trăm" / "điểm %" là hiệu của hai tỷ lệ, `unit="pp"`, KHÔNG phải tăng trưởng của tỷ lệ.
   - "gấp mấy lần" / "gấp bao nhiêu lần" / "bằng bao nhiêu lần" khi chia hai giá trị cùng đơn vị (tỷ lệ / tỷ lệ hoặc VND / VND, vd tài sản/tài sản hoặc nợ/vốn): dùng phép chia ngoài cùng với `unit="times"`.
   - **`nci` là số dư Vốn (`BS.NCI`), KHÔNG phải LNST!** LNST CĐKKS là `npat - npat_parent`. Vốn chủ mẹ là `equity_parent` HOẶC `equity_total - nci` (không lấy `equity_parent - nci`).
   - Bình quân đầu/cuối năm YYYY: `avg(x, x@FY<YYYY-1>)` với `period="FY<YYYY>"`. Ngân hàng hỏi trực tiếp `total_liabilities` vẫn dùng `total_liabilities`.
   - Nhãn kỳ CHỈ dùng: `FY2024`, `2024Q4`, `2024-12-31`, `9M2024`, `TTM@2024-12-31`. Công thức hỏi theo năm `YYYY` đặt `period="FY<YYYY>"`.
3. `kind="clarify"`: khi câu hỏi mơ hồ (vd ngân hàng hỏi doanh thu thuần -> `["bank_nii","bank_toi"]`; đòi MỘT số ROE duy nhất nhưng lẫn hai phạm vi hoặc nói chưa chọn cơ sở mẹ/tổng -> `["roe_ttm","roe_total"]`). Nếu câu yêu cầu rõ ràng CẢ HAI phạm vi để so sánh hoặc chia, dùng `kind="formula"`. Bắt buộc giữ `metric`, `tickers`, `period` (nếu câu đã nêu), `candidates` (thuộc {sorted(CLARIFY_TOKENS)}, mã chỉ số hoặc nhãn kỳ) và `reason`.
4. `kind="unsupported"`: khi câu thực sự nằm ngoài các phép trên. Nêu `category` thuộc {list(UNSUPPORTED_CATEGORIES)}, `reason`, giữ `tickers`/`period` nếu có.

## Danh mục 18 chỉ số tra cứu (16 Semantic Layer + 2 khoản mục BS gốc)
{_catalog_table()}

## Ví dụ mẫu (chỉ dùng mã giả lập)
""" + "\n\n".join(f"Câu: {q}\nJSON:\n{json.dumps(a, ensure_ascii=False)}" for q, a in EXAMPLES) + "\n"
