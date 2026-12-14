from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ComparisonStatus = Literal[
    "improved",
    "regressed",
    "unchanged",
]


class BenchmarkConfig(BaseModel):
    warmup_iterations: int = Field(default=3, ge=0, le=100)
    iterations: int = Field(default=20, ge=2, le=1000)
    operations_per_iteration: int = Field(default=1, ge=1)


class BenchmarkSample(BaseModel):
    iteration: int = Field(ge=1)
    duration_ms: float = Field(ge=0)
    cpu_time_ms: float = Field(ge=0)
    rss_before_bytes: int = Field(ge=0)
    rss_after_bytes: int = Field(ge=0)
    rss_delta_bytes: int


class BenchmarkEnvironment(BaseModel):
    operating_system: str
    architecture: str
    python_version: str
    logical_processors: int
    physical_memory_bytes: int


class BenchmarkResult(BaseModel):
    name: str
    timestamp: datetime
    environment: BenchmarkEnvironment
    config: BenchmarkConfig

    samples: list[BenchmarkSample]

    minimum_ms: float = Field(ge=0)
    maximum_ms: float = Field(ge=0)
    mean_ms: float = Field(ge=0)
    median_ms: float = Field(ge=0)
    p95_ms: float = Field(ge=0)
    p99_ms: float = Field(ge=0)
    standard_deviation_ms: float = Field(ge=0)

    mean_cpu_time_ms: float = Field(ge=0)
    maximum_sampled_rss_bytes: int = Field(ge=0)
    mean_rss_delta_bytes: float

    operations_per_second: float | None = None


class BenchmarkComparison(BaseModel):
    baseline_name: str
    candidate_name: str

    baseline_median_ms: float
    candidate_median_ms: float

    baseline_p95_ms: float
    candidate_p95_ms: float

    improvement_percent: float | None = None
    p95_improvement_percent: float | None = None
    speedup: float | None = None

    tolerance_percent: float = Field(ge=0)

    status: ComparisonStatus
