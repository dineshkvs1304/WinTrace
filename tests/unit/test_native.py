import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from wintrace.collectors.native import (
    NativeCollector,
    NativeCollectorError,
    NativeMetrics,
)


@pytest.fixture
def sample_metrics() -> dict[str, int | float | str]:
    return {
        "cpu_percent": 25.5,
        "total_memory_bytes": 16000,
        "available_memory_bytes": 6000,
        "total_virtual_bytes": 100000,
        "available_virtual_bytes": 80000,
        "memory_load_percent": 62,
        "uptime_ms": 5000,
        "logical_processors": 8,
        "page_size": 4096,
        "architecture": "x64",
        "process_count": 200,
        "thread_count": 2000,
        "handle_count": 50000,
        "battery_percent": 80,
        "battery_life_seconds": 7200,
        "ac_line_status": 0,
    }


@pytest.fixture
def executable(tmp_path: Path) -> Path:
    path = tmp_path / "wintrace-native.exe"
    path.touch()

    return path


def test_metrics_properties(
    sample_metrics: dict[str, int | float | str],
) -> None:
    metrics = NativeMetrics.model_validate(sample_metrics)

    assert metrics.used_memory_bytes == 10000
    assert metrics.uptime_seconds == 5.0
    assert metrics.is_plugged_in is False


def test_unknown_power_status(
    sample_metrics: dict[str, int | float | str],
) -> None:
    sample_metrics["ac_line_status"] = -1

    metrics = NativeMetrics.model_validate(sample_metrics)

    assert metrics.is_plugged_in is None


def test_connected_power(
    sample_metrics: dict[str, int | float | str],
) -> None:
    sample_metrics["ac_line_status"] = 1

    metrics = NativeMetrics.model_validate(sample_metrics)

    assert metrics.is_plugged_in is True


def test_invalid_cpu_usage(
    sample_metrics: dict[str, int | float | str],
) -> None:
    sample_metrics["cpu_percent"] = 150

    with pytest.raises(ValidationError):
        NativeMetrics.model_validate(sample_metrics)


def test_missing_executable(tmp_path: Path) -> None:
    collector = NativeCollector(tmp_path / "missing.exe")

    assert collector.is_available() is False

    with pytest.raises(NativeCollectorError, match="not found"):
        collector.collect()


def test_successful_collection(
    executable: Path,
    sample_metrics: dict[str, int | float | str],
) -> None:
    result = subprocess.CompletedProcess(
        args=[str(executable)],
        returncode=0,
        stdout=json.dumps(sample_metrics),
        stderr="",
    )

    with patch(
        "wintrace.collectors.native.subprocess.run",
        return_value=result,
    ):
        metrics = NativeCollector(executable).collect()

    assert metrics.cpu_percent == 25.5
    assert metrics.logical_processors == 8


def test_collection_timeout(executable: Path) -> None:
    with patch(
        "wintrace.collectors.native.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd=str(executable),
            timeout=5,
        ),
    ):
        with pytest.raises(NativeCollectorError, match="timed out"):
            NativeCollector(executable).collect()


def test_invalid_json(executable: Path) -> None:
    result = subprocess.CompletedProcess(
        args=[str(executable)],
        returncode=0,
        stdout="invalid json",
        stderr="",
    )

    with patch(
        "wintrace.collectors.native.subprocess.run",
        return_value=result,
    ):
        with pytest.raises(NativeCollectorError, match="invalid metrics"):
            NativeCollector(executable).collect()


def test_native_process_failure(executable: Path) -> None:
    with patch(
        "wintrace.collectors.native.subprocess.run",
        side_effect=subprocess.CalledProcessError(
            returncode=1,
            cmd=str(executable),
            stderr="Windows API failure",
        ),
    ):
        with pytest.raises(
            NativeCollectorError,
            match="Windows API failure",
        ):
            NativeCollector(executable).collect()


def test_invalid_payload(executable: Path) -> None:
    result = subprocess.CompletedProcess(
        args=[str(executable)],
        returncode=0,
        stdout='{"cpu_percent": 10}',
        stderr="",
    )

    with patch(
        "wintrace.collectors.native.subprocess.run",
        return_value=result,
    ):
        with pytest.raises(NativeCollectorError, match="invalid metrics"):
            NativeCollector(executable).collect()
