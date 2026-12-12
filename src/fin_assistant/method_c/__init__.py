"""Phương pháp C (TV2, GĐ3): LLM sinh truy vấn JSON ``c-query-1.0`` → bộ thực thi giới hạn phép toán.

- :mod:`.language` — ngôn ngữ truy vấn, bộ chuyển sang ``semantic.Query``, phân loại câu không biểu đạt được.
- :mod:`.executor` — bộ thực thi (dùng chung thư viện chỉ số với B và đường xuất Output Contract với B0).
- :mod:`.prompt` — prompt đóng băng (phiên bản + SHA-256).
- :mod:`.pipeline` — :class:`MethodC`: gọi LLM, tự sửa trong ngân sách, ghi log.
- :mod:`.diagnostics` — bộ chạy truy vấn chuẩn của người gán nhãn (thí nghiệm chẩn đoán, mục 6.5).

Đặc tả: ``docs/specs/phuong-phap-c.md``.
"""

from .diagnostics import annotator_to_c, evaluate_tree, run_case, run_register
from .executor import C_EXECUTOR_VERSION, answer_request, run_request
from .language import (
    C_LANGUAGE_VERSION,
    UNSUPPORTED_CATEGORIES,
    CLanguageError,
    CRequest,
    json_schema,
    parse_request,
    resolve_period,
)
from .pipeline import MethodC, outcome_of, run_offline
from .prompt import PROMPT_SHA256, PROMPT_VERSION, SYSTEM_PROMPT

__all__ = [
    "C_EXECUTOR_VERSION",
    "C_LANGUAGE_VERSION",
    "CLanguageError",
    "CRequest",
    "MethodC",
    "PROMPT_SHA256",
    "PROMPT_VERSION",
    "SYSTEM_PROMPT",
    "UNSUPPORTED_CATEGORIES",
    "annotator_to_c",
    "answer_request",
    "evaluate_tree",
    "json_schema",
    "outcome_of",
    "parse_request",
    "resolve_period",
    "run_case",
    "run_offline",
    "run_register",
    "run_request",
]
