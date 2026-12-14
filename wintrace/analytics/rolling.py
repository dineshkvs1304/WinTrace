import statistics
from collections import deque

from wintrace.analytics.models import MetricPoint, RollingPoint
from wintrace.analytics.series import normalize_points


def calculate_rolling_statistics(
    points: list[MetricPoint],
    window: int = 10,
) -> list[RollingPoint]:
    if window < 2:
        raise ValueError("Rolling window must contain at least two samples")

    ordered = normalize_points(points)

    buffer: deque[float] = deque(maxlen=window)

    results: list[RollingPoint] = []

    for point in ordered:
        buffer.append(point.value)

        if len(buffer) < window:
            continue

        results.append(
            RollingPoint(
                timestamp=point.timestamp,
                sample_count=len(buffer),
                mean=statistics.mean(buffer),
                standard_deviation=statistics.pstdev(buffer),
            )
        )

    return results
