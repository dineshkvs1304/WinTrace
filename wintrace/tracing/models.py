from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TraceState = Literal[
    "idle",
    "recording",
    "completed",
    "cancelled",
    "failed",
]


class TraceSession(BaseModel):
    session_id: str
    profile: str
    state: TraceState = "idle"

    started_at: datetime | None = None
    finished_at: datetime | None = None

    duration_seconds: float | None = Field(default=None, ge=0)

    trace_path: str | None = None
    trace_size_bytes: int | None = Field(default=None, ge=0)

    error: str | None = None


class TraceEventFrequency(BaseModel):
    name: str
    count: int = Field(ge=1)
    percentage: float = Field(ge=0, le=100)


class TraceAnalysis(BaseModel):
    timestamp: datetime

    source_file: str
    source_size_bytes: int = Field(ge=0)

    total_events: int = Field(ge=0)
    unique_event_types: int = Field(ge=0)

    provider_counts: list[TraceEventFrequency]
    event_type_counts: list[TraceEventFrequency]

    analysis_duration_ms: float = Field(ge=0)

    warnings: list[str] = Field(default_factory=list)


class CpuExperimentResult(BaseModel):
    duration_seconds: float = Field(gt=0)

    baseline_cpu_percent: float = Field(ge=0, le=100)
    workload_cpu_percent: float = Field(ge=0, le=100)
    recovery_cpu_percent: float = Field(ge=0, le=100)

    peak_cpu_percent: float = Field(ge=0, le=100)

    worker_count: int = Field(gt=0)
    samples_collected: int = Field(gt=0)

    trace_session: TraceSession
