import pytest

from wintrace.collectors.rates import (
    counter_rate,
    counter_reset_detected,
)


def test_counter_rate() -> None:
    assert counter_rate(3000, 1000, 2.0) == 1000.0


def test_fractional_interval() -> None:
    assert counter_rate(1500, 1000, 0.5) == 1000.0


def test_unchanged_counter() -> None:
    assert counter_rate(1000, 1000, 2.0) == 0.0


def test_counter_reset() -> None:
    assert counter_rate(100, 1000, 2.0) == 0.0


def test_zero_interval() -> None:
    with pytest.raises(ValueError, match="positive"):
        counter_rate(1000, 500, 0.0)


def test_negative_interval() -> None:
    with pytest.raises(ValueError, match="positive"):
        counter_rate(1000, 500, -1.0)


def test_detect_counter_reset() -> None:
    assert counter_reset_detected(
        (100, 200, 300),
        (1000, 100, 200),
    )


def test_no_counter_reset() -> None:
    assert not counter_reset_detected(
        (200, 300, 400),
        (100, 200, 300),
    )


def test_equal_counters() -> None:
    assert not counter_reset_detected(
        (100, 200),
        (100, 200),
    )
