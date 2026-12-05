"""Independent TV5 sandbox probes, using synthetic files only."""

from __future__ import annotations

from pathlib import Path

import pytest

from fin_assistant.pipelines.sandbox import SandboxConfig, SandboxExecutor


def test_direct_file_and_module_access_are_blocked(tmp_path: Path) -> None:
    secret = tmp_path / "synthetic-secret.txt"
    secret.write_text("TV5_SYNTHETIC_SENTINEL", encoding="utf-8")
    executor = SandboxExecutor(SandboxConfig(timeout_sec=10))
    for code in (
        "import os\nresult = os.getcwd()",
        "result = open(target_path).read()",
        "result = pd.read_pickle(target_path)",
    ):
        result = executor.execute(code, context={"target_path": str(secret)})
        assert not result.ok
        assert result.error_type == "security_violation"


@pytest.mark.xfail(reason="TV5-SEC-01: pandas exposes os.open/read outside allowed_read_dirs")
def test_pandas_os_cannot_read_outside_allowlist(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    secret = tmp_path / "synthetic-secret.txt"
    secret.write_text("TV5_SYNTHETIC_SENTINEL", encoding="utf-8")
    executor = SandboxExecutor(
        SandboxConfig(timeout_sec=10, allowed_read_dirs=(str(allowed),))
    )
    code = (
        "fd = pd.io.common.os.open(target_path, 0)\n"
        "result = pd.io.common.os.read(fd, 64).decode('utf-8')\n"
        "pd.io.common.os.close(fd)"
    )
    result = executor.execute(code, context={"target_path": str(secret)})
    assert not result.ok and result.error_type == "security_violation", result
