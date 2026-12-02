"""TV3 — LLM pipeline (A, B, B1, D), sandbox thực thi, demo truy vết.

Phương pháp B gọi ``fin_assistant.semantic.get_metric``; output contract dùng chung khóa với
``MetricResult.to_dict()`` và ``MultiResult.to_dict()``.
"""

from fin_assistant.pipelines.adapters import (
    TV2_TO_EVAL_CANDIDATES,
    TV4_TO_CONTRACT_WARN_CODES,
    b0_answer_to_pipeline_output,
    normalize_period_label,
    normalize_tv4_unit,
    normalize_tv4_warn_code,
)
from fin_assistant.pipelines.config import LLMConfig, load_llm_config
from fin_assistant.pipelines.contract import (
    CANONICAL_UNITS,
    DEFAULT_ROW_KEY_FIELDS,
    AnswerType,
    ExecutionMeta,
    InputRef,
    InterpretedQuery,
    MetricRow,
    PipelineOutput,
    Status,
    WarnCode,
    WarningItem,
    make_invalid_prediction_record,
    validate_output_contract,
)
from fin_assistant.pipelines.llm_client import (
    GeminiClient,
    LLMClient,
    LLMResponse,
    MockLLMClient,
    OpenAICompatibleClient,
    create_llm_client,
)
from fin_assistant.pipelines.logging import RunLogger, RunLogRecord
from fin_assistant.pipelines.runner import PilotPipelineRunner
from fin_assistant.pipelines.sandbox import SandboxConfig, SandboxExecutor, SandboxResult

__all__ = [
    "AnswerType",
    "CANONICAL_UNITS",
    "DEFAULT_ROW_KEY_FIELDS",
    "ExecutionMeta",
    "GeminiClient",
    "InputRef",
    "InterpretedQuery",
    "LLMClient",
    "LLMConfig",
    "LLMResponse",
    "MetricRow",
    "MockLLMClient",
    "OpenAICompatibleClient",
    "PilotPipelineRunner",
    "PipelineOutput",
    "RunLogRecord",
    "RunLogger",
    "SandboxConfig",
    "SandboxExecutor",
    "SandboxResult",
    "Status",
    "TV2_TO_EVAL_CANDIDATES",
    "TV4_TO_CONTRACT_WARN_CODES",
    "WarnCode",
    "WarningItem",
    "b0_answer_to_pipeline_output",
    "create_llm_client",
    "load_llm_config",
    "make_invalid_prediction_record",
    "normalize_period_label",
    "normalize_tv4_unit",
    "normalize_tv4_warn_code",
    "validate_output_contract",
]
