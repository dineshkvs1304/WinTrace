import platform

import pytest

from wintrace.collectors.native import NativeCollector

collector = NativeCollector()

pytestmark = pytest.mark.skipif(
    platform.system() != "Windows" or not collector.is_available(),
    reason="Requires Windows and a compiled native collector",
)


def test_real_cpu_metrics() -> None:
    metrics = collector.collect()

    assert 0 <= metrics.cpu_percent <= 100
    assert metrics.logical_processors > 0


def test_real_memory_metrics() -> None:
    metrics = collector.collect()

    assert metrics.total_memory_bytes > 0

    assert 0 <= metrics.available_memory_bytes <= metrics.total_memory_bytes

    assert 0 <= metrics.memory_load_percent <= 100


def test_real_process_metrics() -> None:
    metrics = collector.collect()

    assert metrics.process_count > 0
    assert metrics.thread_count > 0
    assert metrics.handle_count > 0


def test_real_hardware_metrics() -> None:
    metrics = collector.collect()

    assert metrics.page_size > 0
    assert metrics.uptime_ms > 0

    assert metrics.architecture in {
        "x64",
        "x86",
        "ARM64",
        "ARM",
        "Unknown",
    }


def test_real_power_metrics() -> None:
    metrics = collector.collect()

    assert -1 <= metrics.battery_percent <= 100
    assert metrics.ac_line_status in {-1, 0, 1}
