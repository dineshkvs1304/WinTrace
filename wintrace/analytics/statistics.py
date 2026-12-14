import math
import statistics

from wintrace.analytics.models import StatisticalSummary


def percentile(values: list[float], percent: float) -> float:
    if not values:
        raise ValueError("Cannot calculate percentile of empty data")

    if not 0 <= percent <= 100:
        raise ValueError("Percentile must be between 0 and 100")

    ordered = sorted(values)

    position = (len(ordered) - 1) * percent / 100

    lower = math.floor(position)
    upper = math.ceil(position)

    if lower == upper:
        return ordered[lower]

    weight = position - lower

    return ordered[lower] + (ordered[upper] - ordered[lower]) * weight


def finite_values(values: list[float]) -> list[float]:
    return [value for value in values if math.isfinite(value)]


def summarize(
    values: list[float],
) -> StatisticalSummary | None:
    valid = finite_values(values)

    if not valid:
        return None

    median = statistics.median(valid)

    deviations = [abs(value - median) for value in valid]

    p25 = percentile(valid, 25)
    p75 = percentile(valid, 75)

    return StatisticalSummary(
        sample_count=len(valid),
        minimum=min(valid),
        maximum=max(valid),
        mean=statistics.mean(valid),
        median=median,
        variance=statistics.pvariance(valid),
        standard_deviation=statistics.pstdev(valid),
        median_absolute_deviation=statistics.median(deviations),
        p25=p25,
        p50=median,
        p75=p75,
        p90=percentile(valid, 90),
        p95=percentile(valid, 95),
        p99=percentile(valid, 99),
        interquartile_range=p75 - p25,
    )
