from datetime import UTC, datetime, timedelta, timezone

import pytest

from wintrace.storage.utils import (
    utc_timestamp,
    validate_limit,
    validate_time_range,
)


def test_utc_normalization() -> None:
    local = datetime(
        2026,
        12,
        14,
        12,
        0,
        tzinfo=timezone(timedelta(hours=5, minutes=30)),
    )

    assert utc_timestamp(local) == ("2026-12-14T06:30:00.000000+00:00")


def test_naive_timestamp_rejected() -> None:
    with pytest.raises(ValueError):
        utc_timestamp(datetime(2026, 12, 14))


def test_valid_time_range() -> None:
    start = datetime.now(UTC)

    end = start + timedelta(hours=1)

    first, second = validate_time_range(
        start,
        end,
    )

    assert first < second


def test_reversed_time_range() -> None:
    now = datetime.now(UTC)

    with pytest.raises(ValueError):
        validate_time_range(
            now,
            now - timedelta(seconds=1),
        )


@pytest.mark.parametrize(
    "limit",
    [0, -1, 100001],
)
def test_invalid_limit(limit: int) -> None:
    with pytest.raises(ValueError):
        validate_limit(limit)


def test_valid_limits() -> None:
    validate_limit(1)
    validate_limit(100000)
