import pytest

from wintrace.collectors.hardware_utils import (
    battery_health_percent,
    battery_wear_percent,
    optional_bool,
    optional_int,
    optional_text,
)


def test_optional_text() -> None:
    assert optional_text("  HP  ") == "HP"


def test_empty_text() -> None:
    assert optional_text("  ") is None
    assert optional_text(None) is None


def test_integer_conversion() -> None:
    assert optional_int("3200") == 3200


@pytest.mark.parametrize(
    "value",
    [None, "unknown", -1, True, float("inf")],
)
def test_invalid_integer(value: object) -> None:
    assert optional_int(value) is None


def test_integer_minimum() -> None:
    assert optional_int(0, minimum=1) is None


def test_integer_maximum() -> None:
    assert (
        optional_int(
            4294967295,
            maximum=4294967294,
        )
        is None
    )


def test_boolean_conversion() -> None:
    assert optional_bool(True) is True
    assert optional_bool(False) is False
    assert optional_bool(1) is True
    assert optional_bool(0) is False


def test_unknown_boolean() -> None:
    assert optional_bool(None) is None
    assert optional_bool("unknown") is None


def test_battery_health() -> None:
    assert battery_health_percent(50000, 40000) == 80.0


def test_missing_battery_capacity() -> None:
    assert battery_health_percent(None, 40000) is None


def test_invalid_battery_capacity() -> None:
    assert battery_health_percent(0, 40000) is None


def test_battery_wear() -> None:
    assert battery_wear_percent(80.0) == 20.0


def test_capacity_above_design() -> None:
    assert battery_health_percent(50000, 51000) == 102.0

    assert battery_wear_percent(102.0) == 0.0


def test_unknown_battery_wear() -> None:
    assert battery_wear_percent(None) is None
