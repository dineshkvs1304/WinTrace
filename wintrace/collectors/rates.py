from dataclasses import dataclass


@dataclass(frozen=True)
class DiskCounters:
    read_bytes: int
    write_bytes: int
    read_count: int
    write_count: int


@dataclass(frozen=True)
class NetworkCounters:
    bytes_sent: int
    bytes_received: int
    packets_sent: int
    packets_received: int


def counter_rate(
    current: int,
    previous: int,
    elapsed_seconds: float,
) -> float:
    if elapsed_seconds <= 0:
        raise ValueError("Elapsed time must be positive")

    difference = current - previous

    if difference < 0:
        return 0.0

    return difference / elapsed_seconds


def counter_reset_detected(
    current: tuple[int, ...],
    previous: tuple[int, ...],
) -> bool:
    return any(new < old for new, old in zip(current, previous, strict=True))
