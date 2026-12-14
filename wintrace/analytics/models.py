from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TrendDirection = Literal[
    "increasing",
    "decreasing",
    "stable",
    "insufficient_data",
]

AnomalyDirection = Literal["high", "low"]


class MetricPoint(BaseModel):
    timestamp: datetime
    value: float


class MetricSeries(BaseModel):
    name: str
    unit: str
    points: list[MetricPoint]


class StatisticalSummary(BaseModel):
    sample_count: int = Field(ge=1)

    minimum: float
    maximum: float
    mean: float
    median: float

    variance: float = Field(ge=0)

    standard_deviation: float = Field(ge=0)

    median_absolute_deviation: float = Field(ge=0)

    p25: float
    p50: float
    p75: float
    p90: float
    p95: float
    p99: float

    interquartile_range: float = Field(ge=0)


class RollingPoint(BaseModel):
    timestamp: datetime
    sample_count: int = Field(ge=1)
    mean: float
    standard_deviation: float = Field(ge=0)


class BaselineProfile(BaseModel):
    metric: str
    unit: str

    window_start: datetime
    window_end: datetime

    statistics: StatisticalSummary

    z_lower: float
    z_upper: float

    modified_z_lower: float
    modified_z_upper: float

    iqr_lower: float
    iqr_upper: float


class AnomalyObservation(BaseModel):
    metric: str
    unit: str
    timestamp: datetime

    observed_value: float
    baseline_median: float

    direction: AnomalyDirection

    z_score: float | None = None
    modified_z_score: float | None = None

    methods: list[str]

    agreement_count: int = Field(ge=1, le=3)

    relative_change: float | None = None


class TrendResult(BaseModel):
    direction: TrendDirection

    sample_count: int = Field(ge=0)

    slope_per_second: float | None = None

    estimated_change: float | None = None

    r_squared: float | None = Field(default=None, ge=0, le=1)


class MetricAnalysis(BaseModel):
    metric: str
    unit: str

    baseline: BaselineProfile | None = None

    observation_statistics: StatisticalSummary | None = None

    rolling_statistics: list[RollingPoint] = Field(default_factory=list)

    trend: TrendResult

    observations_examined: int = Field(ge=0)

    anomalies: list[AnomalyObservation] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)


class AnalyticsReport(BaseModel):
    timestamp: datetime

    analysis_duration_ms: float = Field(ge=0)

    metrics_examined: int = Field(ge=0)

    metrics_with_baselines: int = Field(ge=0)

    total_anomalies: int = Field(ge=0)

    analyses: list[MetricAnalysis]

    warnings: list[str] = Field(default_factory=list)
