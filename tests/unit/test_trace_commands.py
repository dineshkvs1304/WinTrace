import subprocess
from unittest.mock import patch

import pytest

from wintrace.tracing.commands import (
    TraceCommandError,
    run_trace_command,
)


def test_successful_command() -> None:
    result = subprocess.CompletedProcess(
        args=["wpr.exe"],
        returncode=0,
        stdout="Success",
        stderr="",
    )

    with patch(
        "wintrace.tracing.commands.subprocess.run",
        return_value=result,
    ):
        assert run_trace_command(["wpr.exe", "-status"]) == "Success"


def test_empty_command() -> None:
    with pytest.raises(ValueError):
        run_trace_command([])


def test_unsupported_executable() -> None:
    with pytest.raises(ValueError):
        run_trace_command(["cmd.exe"])


def test_command_timeout() -> None:
    with patch(
        "wintrace.tracing.commands.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd="wpr.exe",
            timeout=10,
        ),
    ):
        with pytest.raises(
            TraceCommandError,
            match="timed out",
        ):
            run_trace_command(["wpr.exe"])


def test_command_failure() -> None:
    with patch(
        "wintrace.tracing.commands.subprocess.run",
        side_effect=subprocess.CalledProcessError(
            returncode=1,
            cmd="wpr.exe",
            stderr="Access denied",
        ),
    ):
        with pytest.raises(
            TraceCommandError,
            match="Access denied",
        ):
            run_trace_command(["wpr.exe"])


def test_missing_executable() -> None:
    with patch(
        "wintrace.tracing.commands.subprocess.run",
        side_effect=FileNotFoundError(),
    ):
        with pytest.raises(TraceCommandError):
            run_trace_command(["wpr.exe"])
