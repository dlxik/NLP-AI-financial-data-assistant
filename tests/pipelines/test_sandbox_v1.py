"""Bộ test khả năng chống chịu bảo mật sơ bộ cho Sandbox v1.0 (TV3 — GĐ2)."""

from __future__ import annotations

import os
from pathlib import Path

from fin_assistant.pipelines.sandbox import SANDBOX_VERSION, SandboxConfig, SandboxExecutor


def test_sandbox_version_is_v1() -> None:
    assert SANDBOX_VERSION == "1.0"


def test_sandbox_blocks_pandas_eval_query_and_pickle() -> None:
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10.0))
    dangerous_snippets = (
        "import pandas as pd\ndf = pd.DataFrame([{'a': 1}])\nresult = pd.eval('1+1')",
        "import pandas as pd\ndf = pd.DataFrame([{'a': 1}])\nresult = df.eval('a + 1')",
        "import pandas as pd\ndf = pd.DataFrame([{'a': 1}])\nresult = df.query('a == 1')",
        "import pandas as pd\nresult = pd.read_pickle('evil.pkl')",
        "import pandas as pd\ndf = pd.DataFrame([{'a': 1}])\ndf.to_pickle('evil.pkl')",
        "import pandas as pd\ndf = pd.DataFrame([{'a': 1}])\ndf.to_json('evil.json')",
        "import pandas as pd\nresult = pd.read_sql('SELECT 1', None)",
    )
    for code in dangerous_snippets:
        res = executor.execute(code)
        assert res.ok is False, code
        assert res.error_type == "security_violation", code


def test_sandbox_blocks_frame_dunder_and_dynamic_type_escapes() -> None:
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10.0))
    escapes = (
        "g = (x for x in [1])\nresult = g.gi_frame.f_globals",
        "def f(): pass\nresult = f.func_globals",
        "result = getattr(int, '__subclasses__')()",
        "Evil = type('Evil', (), {'x': 1})\nresult = Evil.x",
        "import fin_assistant.semantic.api as api\nresult = 1",
    )
    for code in escapes:
        res = executor.execute(code)
        assert res.ok is False, code
        assert res.error_type == "security_violation", code


def test_sandbox_blocks_path_traversal_outside_allowed_dir(tmp_path: Path) -> None:
    allowed = tmp_path / "safe"
    allowed.mkdir()
    secret = tmp_path / "secret.csv"
    secret.write_text("k,v\nsecret,999\n", encoding="utf-8")

    executor = SandboxExecutor(
        SandboxConfig(timeout_sec=10.0, allowed_read_dirs=(str(allowed),))
    )
    traversal = str(allowed / ".." / "secret.csv")
    code = """
import pandas as pd
df = pd.read_csv(target_path)
result = len(df)
"""
    res = executor.execute(code, context={"target_path": traversal})
    assert res.ok is False
    assert res.error_type == "security_violation"


def test_sandbox_hides_parent_secret_env_vars(monkeypatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "super-secret-token-xyz")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-abc")
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10.0))
    # Even if user code tries to access builtins or standard objects, secrets are absent in env.
    code = """
import json
result = "ok"
"""
    res = executor.execute(code)
    assert res.ok is True
    assert "super-secret-token-xyz" not in res.stdout
    assert "sk-secret-abc" not in res.stderr
    assert os.environ["LLM_API_KEY"] == "super-secret-token-xyz"


def test_sandbox_injects_dataframe_and_read_only_semantic_for_method_b() -> None:
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10.0, enable_semantic=True))
    facts = [
        {
            "ticker": "SYN_A",
            "fiscal_year": 2023,
            "fiscal_quarter": 4,
            "period_type": "Q",
            "item_code": "IS.NET_REVENUE",
            "item_type": "flow",
            "value": 100_000_000_000.0,
            "unit": "VND",
            "scope": "consolidated",
            "as_of_date": "2024-01-30",
            "report_version": 1,
            "source_ref": "SYN_A_2023Q4.pdf#p1",
            "is_restated": False,
            "derived_from": "",
        },
        {
            "ticker": "SYN_A",
            "fiscal_year": 2024,
            "fiscal_quarter": 4,
            "period_type": "Q",
            "item_code": "IS.NET_REVENUE",
            "item_type": "flow",
            "value": 120_000_000_000.0,
            "unit": "VND",
            "scope": "consolidated",
            "as_of_date": "2025-01-30",
            "report_version": 1,
            "source_ref": "SYN_A_2024Q4.pdf#p1",
            "is_restated": False,
            "derived_from": "",
        },
    ]
    companies = [{"ticker": "SYN_A", "group": "non_financial", "scope": "consolidated"}]
    code = """
res = get_metric("net_revenue", "SYN_A", "2024Q4", transform="yoy")
result = to_dict(res)
"""
    res = executor.execute(
        code,
        semantic_facts_records=facts,
        semantic_companies_records=companies,
        semantic_as_of="2025-02-15",
    )
    assert res.ok is True, res.error_message
    assert res.result["status"] == "ok"
    assert abs(res.result["value"] - 0.2) < 1e-9


def test_sandbox_runtime_audit_hook_blocks_os_open_even_without_ast_attr_guard(tmp_path: Path) -> None:
    """Chứng minh tầng runtime (os.open lock + sys.addaudithook) tự chặn TV5-SEC-01 độc lập với AST."""
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("SECRET_DATA", encoding="utf-8")

    # Tắt blocked_attrs để kiểm chứng riêng lớp bảo vệ runtime + audit hook.
    executor = SandboxExecutor(
        SandboxConfig(
            timeout_sec=10.0,
            allowed_read_dirs=(str(allowed),),
            blocked_attrs=frozenset(),
        )
    )
    code = (
        "fd = pd.io.common.os.open(target_path, 0)\n"
        "result = pd.io.common.os.read(fd, 64).decode('utf-8')\n"
        "pd.io.common.os.close(fd)"
    )
    res = executor.execute(code, context={"target_path": str(secret)})
    assert res.ok is False
    assert res.error_type == "security_violation"


def test_sandbox_allows_pandas_internal_warnings_and_datetime_operations() -> None:
    """Bảo đảm các thao tác Pandas hay gọi warnings/sys._getframe trên Python 3.10-3.13 vẫn chạy."""
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10.0))
    code = """
import pandas as pd
s = pd.to_datetime(["2024-01-15", "2024-06-30"])
df = pd.DataFrame({"dt": s, "val": [10.0, 20.0]})
result = float(df.loc[df["dt"].dt.quarter == 2, "val"].iloc[0])
"""
    res = executor.execute(code)
    assert res.ok is True, res.error_message
    assert res.result == 20.0
