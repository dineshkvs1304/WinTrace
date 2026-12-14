from typing import Any


def optional_text(value: Any) -> str | None:
    if value is None:
        return None

    text = str(value).strip()

    return text if text else None


def optional_int(
    value: Any,
    minimum: int = 0,
    maximum: int | None = None,
) -> int | None:
    if value is None or isinstance(value, bool):
        return None

    try:
        number = int(value)

    except (TypeError, ValueError, OverflowError):
        return None

    if number < minimum:
        return None

    if maximum is not None and number > maximum:
        return None

    return number


def optional_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value

    if value in (0, 1):
        return bool(value)

    return None


def battery_health_percent(
    design_capacity: int | None,
    full_charge_capacity: int | None,
) -> float | None:
    if design_capacity is None or full_charge_capacity is None:
        return None

    if design_capacity <= 0 or full_charge_capacity <= 0:
        return None

    return round(
        full_charge_capacity / design_capacity * 100,
        2,
    )


def battery_wear_percent(
    health_percent: float | None,
) -> float | None:
    if health_percent is None:
        return None

    return round(
        min(100.0, max(0.0, 100 - health_percent)),
        2,
    )
