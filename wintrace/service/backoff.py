def retry_delay(
    failures: int,
    base_seconds: float = 2.0,
    maximum_seconds: float = 120.0,
) -> float:
    if failures < 1:
        raise ValueError("Failure count must be positive")

    if base_seconds <= 0:
        raise ValueError("Base delay must be positive")

    if maximum_seconds < base_seconds:
        raise ValueError("Maximum delay cannot be below base delay")

    exponent = min(failures - 1, 60)

    delay = base_seconds * float(2**exponent)

    return min(delay, maximum_seconds)
