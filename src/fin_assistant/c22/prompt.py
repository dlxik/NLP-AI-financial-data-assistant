"""Prompt và mẫu chuẩn cho Phương pháp ``c-query-2.2`` (chỉ dùng ví dụ giả lập ``SYN_*`` / ``AAA``)."""

from __future__ import annotations

import hashlib
import json

from ..method_c.language import CLARIFY_TOKENS, UNSUPPORTED_CATEGORIES
from ..semantic.api import UNIVERSES
from ..semantic.catalog import BANK, METRICS
from .schema import ALL_OPS, C22_EXTRA_METRICS, C22_LANGUAGE_VERSION

C22_PROMPT_VERSION = "c22-prompt-0.5"

_KIND_PERIODS = {
    "flow": "2024Q3 | FY2024 | 3M/6M/9M2024 | TTM@2024-12-31",
    "ratio_window": "2024Q3 | FY2024 | 3M/6M/9M2024 | TTM@2024-12-31",
    "stock": "2024-12-31 | 2024Q4 | FY2024",
    "ratio_stock": "2024-12-31 | 2024Q4 | FY2024",
    "ratio_ttm": "TTM@2024-12-31 | 2024Q4 | FY2024",
}


def _catalog_table() -> str:
    lines = ["| metric | tên tiếng Việt | đơn vị | nhóm DN | kỳ hợp lệ |", "|---|---|---|---|---|"]
    for m in METRICS.values():
        groups = "ngân hàng" if m.groups == {BANK} else ("phi tài chính" if BANK not in m.groups else "cả hai")
        lines.append(f"| {m.id} | {m.name_vi} | {m.unit} | {groups} | {_KIND_PERIODS[m.kind]} |")
    for mid, meta in C22_EXTRA_METRICS.items():
        lines.append(f"| {mid} | {meta['name_vi']} | {meta['unit']} | {meta['groups']} | {_KIND_PERIODS[meta['kind']]} |")
    return "\n".join(lines)


_EXAMPLES = [
    (
        "Doanh thu thuần quý 2/2023 của SYN_X?",
        {
            "decomposition": {
                "intent": "lookup",
                "tickers": ["SYN_X"],
                "periods": ["2023Q2"],
                "ownership_scope": "not_applicable",
                "expected_unit": "VND",
                "sub_questions": ["Tra doanh thu thuần SYN_X quý 2/2023"],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {
                        "step_id": "Q1",
                        "op": "lookup",
                        "metric": "net_revenue",
                        "tickers": ["SYN_X"],
                        "period": "2023Q2",
                        "unit": "VND",
                    }
                ],
                "output_step": "Q1",
                "output_ticker": "SYN_X",
                "output_period": "2023Q2",
                "output_metric": "net_revenue",
                "output_unit": "VND",
            },
        },
    ),
    (
        "Lợi nhuận gộp của AAA chiếm bao nhiêu phần trăm giá vốn quý 3/2024, biết giá vốn bằng doanh thu thuần trừ lợi nhuận gộp?",
        {
            "decomposition": {
                "intent": "derived_metric",
                "tickers": ["AAA"],
                "periods": ["2024Q3"],
                "ownership_scope": "not_applicable",
                "expected_unit": "ratio",
                "sub_questions": [
                    "Tra doanh thu thuần AAA quý 3/2024",
                    "Tra lợi nhuận gộp AAA quý 3/2024",
                    "Tính giá vốn = doanh thu thuần - lợi nhuận gộp",
                    "Tính tỷ lệ lợi nhuận gộp chia cho giá vốn",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {
                        "step_id": "Q1",
                        "op": "lookup",
                        "metric": "net_revenue",
                        "tickers": ["AAA"],
                        "period": "2024Q3",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q2",
                        "op": "lookup",
                        "metric": "gross_profit",
                        "tickers": ["AAA"],
                        "period": "2024Q3",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q3",
                        "op": "subtract",
                        "operands": ["Q1", "Q2"],
                        "depends_on": ["Q1", "Q2"],
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q4",
                        "op": "divide",
                        "operands": ["Q2", "Q3"],
                        "depends_on": ["Q2", "Q3"],
                        "unit": "ratio",
                    },
                ],
                "output_step": "Q4",
                "output_ticker": "AAA",
                "output_period": "2024Q3",
                "output_metric": "formula",
                "output_unit": "ratio",
            },
        },
    ),
    (
        "Trung bình cộng lợi nhuận gộp quý 3/2024 và quý 3/2023 của SYN_Y?",
        {
            "decomposition": {
                "intent": "derived_metric",
                "tickers": ["SYN_Y"],
                "periods": ["2024Q3", "2023Q3"],
                "ownership_scope": "not_applicable",
                "expected_unit": "VND",
                "sub_questions": [
                    "Tra lợi nhuận gộp SYN_Y 2024Q3",
                    "Tra lợi nhuận gộp SYN_Y 2023Q3",
                    "Tính trung bình cộng hai giá trị",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {
                        "step_id": "Q1",
                        "op": "lookup",
                        "metric": "gross_profit",
                        "tickers": ["SYN_Y"],
                        "period": "2024Q3",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q2",
                        "op": "lookup",
                        "metric": "gross_profit",
                        "tickers": ["SYN_Y"],
                        "period": "2023Q3",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q3",
                        "op": "avg",
                        "operands": ["Q1", "Q2"],
                        "depends_on": ["Q1", "Q2"],
                        "unit": "VND",
                    },
                ],
                "output_step": "Q3",
                "output_ticker": "SYN_Y",
                "output_period": "2024Q3",
                "output_metric": "formula",
                "output_unit": "VND",
            },
        },
    ),
    (
        "Tốc độ tăng doanh thu thuần năm 2024 so với năm 2023 của SYN_X theo tỷ lệ?",
        {
            "decomposition": {
                "intent": "compare_change",
                "tickers": ["SYN_X"],
                "periods": ["FY2024", "FY2023"],
                "ownership_scope": "not_applicable",
                "expected_unit": "ratio",
                "sub_questions": [
                    "Tra doanh thu thuần SYN_X năm FY2024",
                    "Tra doanh thu thuần SYN_X năm FY2023",
                    "Tính tốc độ tăng = (Q1 - Q2) / Q2 bằng pct_change",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {
                        "step_id": "Q1",
                        "op": "lookup",
                        "metric": "net_revenue",
                        "tickers": ["SYN_X"],
                        "period": "FY2024",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q2",
                        "op": "lookup",
                        "metric": "net_revenue",
                        "tickers": ["SYN_X"],
                        "period": "FY2023",
                        "unit": "VND",
                    },
                    {
                        "step_id": "Q3",
                        "op": "pct_change",
                        "operands": ["Q1", "Q2"],
                        "depends_on": ["Q1", "Q2"],
                        "unit": "ratio",
                    },
                ],
                "output_step": "Q3",
                "output_ticker": "SYN_X",
                "output_period": "FY2024",
                "output_metric": "formula",
                "output_unit": "ratio",
            },
        },
    ),
    (
        "ROE toàn tập đoàn trên vốn cổ đông mẹ năm 2024 của SYN_X là bao nhiêu?",
        {
            "decomposition": {
                "intent": "clarify",
                "tickers": ["SYN_X"],
                "periods": ["FY2024"],
                "ownership_scope": "ambiguous",
                "expected_unit": "ratio",
                "sub_questions": ["Xác định cơ sở ROE cổ đông mẹ hay toàn tập đoàn"],
                "ambiguity_reason": "Câu hỏi nêu đồng thời toàn tập đoàn và cổ đông mẹ.",
                "clarify_candidates": ["roe_ttm", "roe_total"],
            },
            "plan": {
                "kind": "clarify",
                "metric": "roe_ttm",
                "tickers": ["SYN_X"],
                "period": "FY2024",
                "candidates": ["roe_ttm", "roe_total"],
                "reason": "Bạn muốn tính ROE theo cổ đông công ty mẹ (roe_ttm) hay toàn tập đoàn (roe_total)?",
            },
        },
    ),
    (
        "Dự báo giá cổ phiếu SYN_Z tháng tới?",
        {
            "decomposition": {
                "intent": "unsupported",
                "tickers": ["SYN_Z"],
                "periods": [],
                "ownership_scope": "not_applicable",
                "expected_unit": None,
                "sub_questions": [],
            },
            "plan": {
                "kind": "unsupported",
                "category": "non_data_question",
                "tickers": ["SYN_Z"],
                "reason": "Hệ thống chỉ tra cứu và tính toán trên số liệu BCTC quá khứ, không dự báo giá cổ phiếu.",
            },
        },
    ),
]


def _render_system_prompt() -> str:
    examples_txt = "\n\n".join(
        f"Câu: {q}\nJSON:\n{json.dumps(ans, ensure_ascii=False)}" for q, ans in _EXAMPLES
    )
    return f"""Bạn là bộ lập kế hoạch truy vấn tài chính VN30 theo ngôn ngữ {C22_LANGUAGE_VERSION}.
Trả về DUY NHẤT một JSON object hợp lệ gồm 2 khóa: `decomposition` và `plan`. Không viết mã Python, không bịa số.

## Bước 1 (`decomposition`): Phân rã câu hỏi trước khi lập kế hoạch
- `intent`: `lookup` | `compare_change` | `rank` | `screen` | `derived_metric` | `clarify` | `unsupported`.
- `tickers`: mã chứng khoán viết hoa nêu trong câu.
- `periods`: nhãn kỳ nêu trong câu (`2024Q3`, `FY2024`, `9M2024`, `TTM@2024-12-31`, `2024-12-31`).
- `ownership_scope`: `parent` (cổ đông mẹ / mặc định ROE nếu không nói khác), `total` (toàn tập đoàn/gồm CĐKKS), `not_applicable`, hoặc `ambiguous` (nếu mâu thuẫn).
- `expected_unit`: `VND` | `ratio` | `pp` | `times` | `null`.
- `sub_questions`: danh sách câu hỏi con theo đúng thứ tự tính toán.

## Bước 2 (`plan`): Chọn một trong 3 `kind`
1. `kind="plan"`: gồm `steps` (mảng bước có `step_id` = `Q1`, `Q2`, ...) và `output_step`.
   - Thao tác tra cứu từ Semantic Layer (`lookup`, `rank`, `screen`): dùng đúng mã chỉ số trong bảng dưới, truyền `tickers` (hoặc `universe` thuộc {list(UNIVERSES)}), `period`, `unit`.
     Với `rank`: thêm `order` (`desc`|`asc`), `top_n`. Với `screen`: thêm `cmp` (`>`|`>=`|`<`|`<=`), `threshold`. Có thể kèm `change` (`yoy`|`qoq`), `change_unit` (`pct`|`pp`|`vnd`).
   - Thao tác ghép nhiều bước (`add`, `subtract`, `multiply`, `divide`, `avg`, `pct_change`, `diff_pp`): CHỈ dùng `operands: [left_step_id, right_step_id]` và `depends_on: [...]`, TUYỆT ĐỐI KHÔNG đặt số thô vào `operands`.
   - Chú ý thứ tự `operands`: phép `subtract` = `left - right`; phép `divide` = `left / right` (tử số đứng trước, mẫu số đứng sau); phép `pct_change` = `(left - right) / right` (kỳ mới/đích đứng trước, kỳ gốc đứng sau).
   - Câu hỏi dùng "điểm phần trăm" / "điểm %" dùng `diff_pp` hoặc `subtract` hai tỷ lệ `ratio` (đơn vị `pp`), KHÔNG dùng `pct_change`.
   - Câu hỏi "gấp mấy lần" / "gấp bao nhiêu lần" / "bằng bao nhiêu lần" khi chia hai giá trị cùng đơn vị (`ratio / ratio` hoặc `VND / VND`, vd tài sản/tài sản hoặc nợ/vốn): dùng `op="divide"` với `unit="times"` và `output_unit="times"`.
   - Với chỉ số đã có sẵn trong bảng 18 chỉ số (như `gross_margin`, `net_margin`, `roe_ttm`, `roa_ttm`, `liabilities_to_equity`) và đề không đổi công thức chuẩn, ưu tiên dùng 1 bước `lookup` trực tiếp; nếu ghép thủ công bằng `divide`, luôn nhớ nối đủ bước cuối vào `output_step` và đặt `output_unit` khớp đơn vị thật của bước cuối.
   - Chỉ số số dư (`total_assets`, `total_liabilities`, `equity_total`, `nci`, `equity_parent`, `liabilities_to_equity`) có `period` là `YYYY-MM-DD` (vd `2024-12-31`), `YYYYQn` hoặc `FY<YYYY>`.
   - **`nci` là số dư Vốn trên Bảng cân đối (`BS.NCI`), TUYỆT ĐỐI KHÔNG phải LNST!** Để tính **LNST cổ đông không kiểm soát** luôn dùng `lookup npat` + `lookup npat_parent` + `subtract [npat, npat_parent]`.
   - **Vốn chủ cổ đông mẹ:** dùng duy nhất 1 bước `lookup equity_parent` HOẶC `lookup equity_total` + `lookup nci` + `subtract [equity_total, nci]` (không tra cả `equity_parent` lẫn `nci` dư thừa).
   - **Số dư bình quân đầu và cuối năm YYYY:** tra 2 bước `FY<YYYY>` và `FY<YYYY-1>` rồi dùng `op="avg"` (KHÔNG lặp cùng 1 bước trong `add`).
   - Trong mỗi bước JSON, **chỉ ghi các trường cần thiết** (KHÔNG thêm `order`, `top_n`, `cmp`, `threshold` vào bước `lookup`/`add`/`subtract`/`divide`/`avg`/`pct_change`/`diff_pp`).
   - Với công thức ghép nhiều bước hỏi theo năm `YYYY` (hoặc cuối `YYYY`), luôn đặt `output_period="FY<YYYY>"`.
   - Khi ngân hàng được hỏi trực tiếp `total_liabilities` (không suy từ khoản mục khác), vẫn lập bước `lookup` `total_liabilities` để bộ thực thi trả `missing_data` khi thiếu dòng gốc.
   - Nhãn kỳ `period` CHỈ dùng đúng mẫu: `FY2024` (cả năm 4 chữ số), `2024Q4` (quý), `2024-12-31` (ngày cuối quý), `9M2024` (lũy kế), `TTM@2024-12-31`. **CẤM** viết `FY2024Q4`, `FY25`, `FY2023-12-31`, `FY2023-FY2022`.
   - **Mọi bước `Q1, Q2, ...` trong `steps` PHẢI được nối vào `output_step` cuối cùng** — không dừng sau bước `lookup` nếu đề hỏi tăng trưởng (`pct_change`), tỷ lệ (`divide`), chênh lệch (`subtract`/`diff_pp`), hay tổng (`add`).
2. `kind="clarify"`: khi câu hỏi mơ hồ (vd ngân hàng hỏi doanh thu thuần -> `["bank_nii","bank_toi"]`; đòi MỘT số ROE duy nhất nhưng lẫn hai phạm vi hoặc nói chưa chọn cơ sở mẹ/tổng -> `["roe_ttm","roe_total"]`). Nếu câu yêu cầu rõ ràng CẢ HAI phạm vi để so sánh hoặc chia, lập `kind="plan"`. Bắt buộc giữ `metric`, `tickers`, `period` (nếu câu đã nêu), `candidates` (thuộc {sorted(CLARIFY_TOKENS)}, mã chỉ số hoặc nhãn kỳ) và `reason`.
3. `kind="unsupported"`: khi câu thực sự nằm ngoài tập thao tác {sorted(ALL_OPS)} và không thể phân rã. Nêu `category` thuộc {list(UNSUPPORTED_CATEGORIES)}, `reason`, giữ `tickers`/`period` nếu có.

## Danh mục 18 chỉ số tra cứu (16 Semantic Layer + 2 khoản mục BS gốc)
{_catalog_table()}

## Ví dụ mẫu (chỉ dùng mã giả lập)
{examples_txt}
"""


C22_SYSTEM_PROMPT = _render_system_prompt()
C22_PROMPT_SHA256 = hashlib.sha256(C22_SYSTEM_PROMPT.encode("utf-8")).hexdigest()

C22_REPAIR_TEMPLATE = (
    "{base}\n\n"
    "[LỖI KẾ HOẠCH LƯỢT TRƯỚC ({stage} · {category})]: {error}\n"
    "Hãy sửa lại đúng trường/bước bị lỗi và trả duy nhất một JSON object hợp lệ theo {language}. "
    "Nếu câu hỏi thực sự nằm ngoài khả năng biểu đạt hoặc mơ hồ cần làm rõ, trả `kind=\"unsupported\"` hoặc `kind=\"clarify\"`."
)


def build_user_prompt(question: str, question_date: str | None, tickers: list[str]) -> str:
    return (
        f"Ngày hỏi (as_of): {question_date or 'không giới hạn'}\n"
        f"Mã hợp lệ trong kho: {', '.join(tickers)}\n"
        f"Câu hỏi: {question}\n"
        f"Hãy trả duy nhất một JSON object theo {C22_LANGUAGE_VERSION} (gồm `decomposition` và `plan`)."
    )
