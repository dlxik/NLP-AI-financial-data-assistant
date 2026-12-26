"""Prompt và mẫu chuẩn cho Phương pháp ``c-query-2.2`` (chỉ dùng ví dụ giả lập ``SYN_*`` / ``AAA``)."""

from __future__ import annotations

import hashlib
import json

from ..method_c.language import CLARIFY_TOKENS, UNSUPPORTED_CATEGORIES
from ..semantic.api import UNIVERSES
from ..semantic.catalog import BANK, METRICS
from .schema import ALL_OPS, C22_EXTRA_METRICS, C22_LANGUAGE_VERSION

C22_PROMPT_VERSION = "c22-prompt-0.8"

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
        "Lấy lợi nhuận gộp trừ LNST hợp nhất năm 2024 của SYN_X rồi chia cho tổng tài sản bình quân đầu và cuối năm thì được tỷ lệ bao nhiêu?",
        {
            "decomposition": {
                "intent": "derived_metric",
                "tickers": ["SYN_X"],
                "periods": ["FY2024", "FY2023"],
                "ownership_scope": "total",
                "expected_unit": "ratio",
                "sub_questions": [
                    "Tra lợi nhuận gộp SYN_X năm FY2024",
                    "Tra LNST hợp nhất SYN_X năm FY2024",
                    "Tính chênh lệch lợi nhuận gộp trừ LNST hợp nhất",
                    "Tra tổng tài sản SYN_X cuối năm FY2024",
                    "Tra tổng tài sản SYN_X cuối năm FY2023",
                    "Tính tổng tài sản bình quân = avg(Q4, Q5)",
                    "Chia Q3 cho Q6 theo tỷ lệ",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {"step_id": "Q1", "op": "lookup", "metric": "gross_profit", "tickers": ["SYN_X"], "period": "FY2024", "unit": "VND"},
                    {"step_id": "Q2", "op": "lookup", "metric": "npat", "tickers": ["SYN_X"], "period": "FY2024", "unit": "VND"},
                    {"step_id": "Q3", "op": "subtract", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "VND"},
                    {"step_id": "Q4", "op": "lookup", "metric": "total_assets", "tickers": ["SYN_X"], "period": "FY2024", "unit": "VND"},
                    {"step_id": "Q5", "op": "lookup", "metric": "total_assets", "tickers": ["SYN_X"], "period": "FY2023", "unit": "VND"},
                    {"step_id": "Q6", "op": "avg", "operands": ["Q4", "Q5"], "depends_on": ["Q4", "Q5"], "unit": "VND"},
                    {"step_id": "Q7", "op": "divide", "operands": ["Q3", "Q6"], "depends_on": ["Q3", "Q6"], "unit": "ratio"},
                ],
                "output_step": "Q7",
                "output_ticker": "SYN_X",
                "output_period": "FY2024",
                "output_metric": "formula",
                "output_unit": "ratio",
            },
        },
    ),
    (
        "Thu nhập lãi thuần quý 4/2024 của ngân hàng SYN_B bằng bao nhiêu lần lợi nhuận sau thuế?",
        {
            "decomposition": {
                "intent": "derived_metric",
                "tickers": ["SYN_B"],
                "periods": ["2024Q4"],
                "ownership_scope": "total",
                "expected_unit": "times",
                "sub_questions": [
                    "Tra thu nhập lãi thuần SYN_B quý 4/2024",
                    "Tra LNST hợp nhất SYN_B quý 4/2024",
                    "Chia Q1 cho Q2 theo số lần",
                ],
            },
            "plan": {
                "kind": "plan",
                "steps": [
                    {"step_id": "Q1", "op": "lookup", "metric": "bank_nii", "tickers": ["SYN_B"], "period": "2024Q4", "unit": "VND"},
                    {"step_id": "Q2", "op": "lookup", "metric": "npat", "tickers": ["SYN_B"], "period": "2024Q4", "unit": "VND"},
                    {"step_id": "Q3", "op": "divide", "operands": ["Q1", "Q2"], "depends_on": ["Q1", "Q2"], "unit": "times"},
                ],
                "output_step": "Q3",
                "output_ticker": "SYN_B",
                "output_period": "2024Q4",
                "output_metric": "formula",
                "output_unit": "times",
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
   - Thao tác ghép (`add`, `subtract`, `multiply`, `divide`, `avg`, `pct_change`, `diff_pp`): `operands` CHỈ nhận 2 `step_id` đã khai báo ở các bước trước (vd `["Q1", "Q2"]`) kèm `depends_on: [...]` — KHÔNG đặt số thô, tên chỉ số hay kỳ vào `operands`.
   - Thứ tự `operands`: `subtract` = `left - right`; `divide` = `left / right`; `pct_change` = `(left - right) / right` (kỳ mới đứng trước, kỳ gốc đứng sau); "điểm phần trăm" / "điểm %" dùng `diff_pp` (trên 2 `ratio`, đơn vị `pp`), KHÔNG dùng `pct_change`.
   - Câu hỏi "gấp mấy lần" / "gấp bao nhiêu lần" / "bằng bao nhiêu lần" khi chia hai giá trị cùng đơn vị (`ratio / ratio` hoặc `VND / VND`, vd tài sản/tài sản hoặc nợ/vốn): dùng `op="divide"` với `unit="times"` và `output_unit="times"`.
   - Chỉ số có sẵn trong bảng 18 chỉ số (`gross_margin`, `net_margin`, `roe_ttm`, `roa_ttm`, `liabilities_to_equity`) nếu đề không đổi công thức chuẩn thì **ưu tiên 1 bước `lookup` trực tiếp**; nếu ghép thủ công thì đặt `output_metric` đúng tên chỉ số đó và nối đủ bước cuối vào `output_step`.
   - **`nci` là số dư Vốn (`BS.NCI`), KHÔNG phải LNST!** Tính LNST CĐKKS bằng `lookup npat` + `lookup npat_parent` + `subtract [npat, npat_parent]`. Vốn chủ mẹ dùng 1 bước `lookup equity_parent` HOẶC `equity_total - nci` (không lấy `equity_parent - nci`).
   - Bình quân đầu/cuối năm YYYY: tra 2 bước `FY<YYYY>` và `FY<YYYY-1>` rồi `avg [Q_a, Q_b]`. Ngân hàng hỏi trực tiếp `total_liabilities` vẫn lập `lookup` `total_liabilities`.
   - `step_id` chỉ đặt `Q1`, `Q2`, ... (không đặt `output_step`); chỉ ghi trường cần thiết (không thêm `order`/`top_n`/`cmp`/`threshold` vào bước `lookup`/`add`/`subtract`/`divide`/`avg`/`pct_change`/`diff_pp`).
   - Nhãn kỳ CHỈ dùng: `FY2024`, `2024Q4`, `2024-12-31`, `9M2024`, `TTM@2024-12-31`. Công thức nhiều bước hỏi theo năm `YYYY` đặt `output_period="FY<YYYY>"`. Mọi bước phải nối vào `output_step`.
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
    "[JSON LƯỢT TRƯỚC CỦA BẠN]:\n{previous_json}\n\n"
    "[LỖI KẾ HOẠCH LƯỢT TRƯỚC ({stage} · {category})]: {error}\n"
    "Hãy GIỮ lại các phần đúng trong JSON trên, CHỈ sửa đúng trường/bước bị lỗi và trả duy nhất một JSON object hợp lệ theo {language}. "
    "Nếu câu hỏi thực sự nằm ngoài khả năng biểu đạt hoặc mơ hồ cần làm rõ, trả `kind=\"unsupported\"` hoặc `kind=\"clarify\"`."
)

C22_FRESH_REPAIR_TEMPLATE = (
    "{base}\n\n"
    "[LỖI KẾ HOẠCH LƯỢT TRƯỚC ({stage} · {category})]: {error}\n"
    "KHÔNG chép lại JSON lỗi cũ. Hãy lập lại kế hoạch MỚI hoàn toàn từ đầu cho đúng yêu cầu và "
    "trả duy nhất một JSON object hợp lệ theo {language}. "
    "Nếu câu hỏi thực sự nằm ngoài khả năng biểu đạt hoặc mơ hồ cần làm rõ, trả `kind=\"unsupported\"` hoặc `kind=\"clarify\"`."
)


def build_user_prompt(question: str, question_date: str | None, tickers: list[str]) -> str:
    return (
        f"Ngày hỏi (as_of): {question_date or 'không giới hạn'}\n"
        f"Mã hợp lệ trong kho: {', '.join(tickers)}\n"
        f"Câu hỏi: {question}\n"
        f"Hãy trả duy nhất một JSON object theo {C22_LANGUAGE_VERSION} (gồm `decomposition` và `plan`)."
    )
