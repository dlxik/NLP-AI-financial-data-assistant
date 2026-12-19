"""Gói thử nghiệm ``c-query-2.2`` (TV3 GĐ4): phân rã câu hỏi → kế hoạch con → kiểm tra → thực thi."""

from .executor import execute_plan
from .pipeline import MethodC22, MethodC22Pipeline, run_c22_offline
from .prompt import C22_PROMPT_SHA256, C22_PROMPT_VERSION, C22_SYSTEM_PROMPT
from .schema import (
    ALL_OPS,
    C22_ALLOWED_METRICS,
    C22_EXECUTOR_VERSION,
    C22_EXTRA_METRICS,
    C22_LANGUAGE_VERSION,
    CALC_OPS,
    LOOKUP_OPS,
    C22Response,
    DecompositionResult,
    PlanStep,
    SubQueryPlan,
    c22_response_json_schema,
    parse_c22_response,
    topological_order,
)
from .verifier import VerificationIssue, verify_c22_response

__all__ = [
    "ALL_OPS",
    "C22_ALLOWED_METRICS",
    "C22_EXECUTOR_VERSION",
    "C22_EXTRA_METRICS",
    "C22_LANGUAGE_VERSION",
    "C22_PROMPT_SHA256",
    "C22_PROMPT_VERSION",
    "C22_SYSTEM_PROMPT",
    "CALC_OPS",
    "LOOKUP_OPS",
    "C22Response",
    "DecompositionResult",
    "MethodC22",
    "MethodC22Pipeline",
    "PlanStep",
    "SubQueryPlan",
    "VerificationIssue",
    "c22_response_json_schema",
    "execute_plan",
    "parse_c22_response",
    "run_c22_offline",
    "topological_order",
    "verify_c22_response",
]
