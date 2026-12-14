from datetime import UTC, datetime, timedelta

from wintrace.analytics.models import MetricPoint, MetricSeries


def make_metric_series(
    values: list[float],
    name: str = "cpu_utilization",
    unit: str = "%",
    start: datetime | None = None,
    interval: float = 2.0,
) -> MetricSeries:
    if interval <= 0:
        raise ValueError("Sample interval must be positive")

    origin = start or datetime.now(UTC)

    return MetricSeries(
        name=name,
        unit=unit,
        points=[
            MetricPoint(
                timestamp=origin + timedelta(seconds=index * interval),
                value=value,
            )
            for index, value in enumerate(values)
        ],
    )


def make_baseline_and_observations(
    observations: list[float],
    baseline_values: list[float] | None = None,
) -> tuple[MetricSeries, MetricSeries]:
    values = baseline_values if baseline_values is not None else [18.0, 20.0, 22.0, 19.0, 21.0] * 6

    start = datetime.now(UTC)

    baseline = make_metric_series(
        values,
        start=start,
    )

    observation = make_metric_series(
        observations,
        start=start + timedelta(seconds=len(values) * 2),
    )

    return baseline, observation
