import platform
import shutil

import pytest

from wintrace.tracing.commands import run_trace_command
from wintrace.tracing.recorder import TraceRecorder

pytestmark = pytest.mark.skipif(
    platform.system() != "Windows",
    reason="Requires Windows tracing tools",
)


def test_wpr_available() -> None:
    assert shutil.which("wpr.exe") is not None


def test_tracerpt_available() -> None:
    assert shutil.which("tracerpt.exe") is not None


def test_wpr_profiles() -> None:
    output = run_trace_command(
        ["wpr.exe", "-profiles"],
        timeout=30,
    )

    assert "CPU" in output


def test_wpr_status() -> None:
    assert TraceRecorder().status()
