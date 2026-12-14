from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessCounters:
    timestamp: float
    cpu_seconds: float | None
    read_bytes: int | None
    write_bytes: int | None


def calculate_cpu_percent(
    current: float | None,
    previous: float | None,
    elapsed: float,
    logical_cores: int,
) -> float | None:
    if logical_cores < 1:
        raise ValueError("Logical core count must be positive")

    if current is None or previous is None:
        return None

    if elapsed <= 0 or current < previous:
        return None

    usage = (current - previous) / elapsed / logical_cores * 100

    return min(100.0, max(0.0, usage))


def calculate_io_rate(
    current: int | None,
    previous: int | None,
    elapsed: float,
) -> float | None:
    if current is None or previous is None:
        return None

    if elapsed <= 0 or current < previous:
        return None

    return (current - previous) / elapsed
