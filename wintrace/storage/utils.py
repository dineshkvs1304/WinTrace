from datetime import UTC, datetime

TABLE_NAMES = (
    "system_snapshots",
    "process_snapshots",
    "hardware_snapshots",
    "power_snapshots",
    "windows_events",
    "trace_analyses",
    "cpu_experiments",
)


def utc_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("Timestamp must include timezone information")

    return value.astimezone(UTC).isoformat(timespec="microseconds")


def validate_time_range(
    start: datetime,
    end: datetime,
) -> tuple[str, str]:
    start_value = utc_timestamp(start)
    end_value = utc_timestamp(end)

    if start_value > end_value:
        raise ValueError("Start timestamp must not exceed end timestamp")

    return start_value, end_value


def validate_limit(limit: int) -> None:
    if not 1 <= limit <= 100000:
        raise ValueError("Limit must be between 1 and 100000")
