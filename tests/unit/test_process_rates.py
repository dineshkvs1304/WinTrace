import pytest

from wintrace.collectors.process_rates import (
    calculate_cpu_percent,
    calculate_io_rate,
)


def test_normalized_cpu_usage() -> None:
    result = calculate_cpu_percent(
        current=12.0,
        previous=10.0,
        elapsed=2.0,
        logical_cores=8,
    )

    assert result == 12.5


def test_full_cpu_usage() -> None:
    assert calculate_cpu_percent(16.0, 0.0, 2.0, 8) == 100.0


def test_idle_process() -> None:
    assert calculate_cpu_percent(10.0, 10.0, 2.0, 8) == 0.0


def test_cpu_usage_clamped() -> None:
    assert calculate_cpu_percent(100.0, 0.0, 1.0, 8) == 100.0


def test_missing_cpu_counter() -> None:
    assert calculate_cpu_percent(None, 10.0, 2.0, 8) is None


def test_cpu_counter_reset() -> None:
    assert calculate_cpu_percent(5.0, 10.0, 2.0, 8) is None


def test_invalid_cpu_interval() -> None:
    assert calculate_cpu_percent(12.0, 10.0, 0.0, 8) is None


def test_invalid_core_count() -> None:
    with pytest.raises(ValueError, match="positive"):
        calculate_cpu_percent(12.0, 10.0, 2.0, 0)


def test_io_rate() -> None:
    assert calculate_io_rate(5000, 1000, 2.0) == 2000.0


def test_idle_io() -> None:
    assert calculate_io_rate(1000, 1000, 2.0) == 0.0


def test_missing_io_counter() -> None:
    assert calculate_io_rate(5000, None, 2.0) is None


def test_io_counter_reset() -> None:
    assert calculate_io_rate(100, 1000, 2.0) is None


def test_invalid_io_interval() -> None:
    assert calculate_io_rate(5000, 1000, -1.0) is None
