"""TV3 — LLM pipeline (A, B, B1, D), sandbox thực thi, demo truy vết.

Phương pháp B gọi ``fin_assistant.semantic.get_metric``; output contract dùng chung khóa với
``MetricResult.to_dict()`` và ``MultiResult.to_dict()``.
"""

from fin_assistant.pipelines.adapters import (
    TV2_TO_EVAL_CANDIDATES,
    TV4_TO_CONTRACT_WARN_CODES,
    b0_answer_to_pipeline_output,
    dev_case_to_gold_dict,
    normalize_period_label,
    normalize_tv4_unit,
    normalize_tv4_warn_code,
)
from fin_assistant.pipelines.auxiliary import (
    MethodB1Pipeline,
    MethodDPipeline,
    build_duckdb_from_facts,
    validate_readonly_sql,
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
from fin_assistant.pipelines.methods import MethodAPipeline, MethodBPipeline
from fin_assistant.pipelines.phase3_runner import (
    build_protocol_record,
    execute_phase3_plan,
    run_result_to_protocol_record,
)
from fin_assistant.pipelines.runner import PilotPipelineRunner
from fin_assistant.pipelines.sandbox import SANDBOX_VERSION, SandboxConfig, SandboxExecutor, SandboxResult
from fin_assistant.pipelines.wide_table import (
    WIDE_METRIC_COLUMNS,
    WIDE_SCHEMA_AND_FORMULAS_TEXT,
    build_wide_table,
    normalize_wide_dataframe,
)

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
    "MethodAPipeline",
    "MethodB1Pipeline",
    "MethodBPipeline",
    "MethodCPipeline",
    "MethodDPipeline",
    "MetricRow",
    "MockLLMClient",
    "OpenAICompatibleClient",
    "PilotPipelineRunner",
    "PipelineOutput",
    "RunLogRecord",
    "RunLogger",
    "SANDBOX_VERSION",
    "SandboxConfig",
    "SandboxExecutor",
    "SandboxResult",
    "Status",
    "TV2_TO_EVAL_CANDIDATES",
    "TV4_TO_CONTRACT_WARN_CODES",
    "WIDE_METRIC_COLUMNS",
    "WIDE_SCHEMA_AND_FORMULAS_TEXT",
    "WarnCode",
    "WarningItem",
    "b0_answer_to_pipeline_output",
    "build_duckdb_from_facts",
    "build_protocol_record",
    "build_wide_table",
    "create_llm_client",
    "dev_case_to_gold_dict",
    "execute_phase3_plan",
    "load_llm_config",
    "make_invalid_prediction_record",
    "normalize_period_label",
    "normalize_tv4_unit",
    "normalize_tv4_warn_code",
    "normalize_wide_dataframe",
    "run_result_to_protocol_record",
    "validate_output_contract",
    "validate_readonly_sql",
]


def __getattr__(name: str):
    # Phương pháp C (TV2) nạp lười: method_c dùng b0.output, mà b0.output dùng pipelines.contract.
    if name == "MethodCPipeline":
        from fin_assistant.method_c.pipeline import MethodCPipeline

        return MethodCPipeline
    raise AttributeError(name)
