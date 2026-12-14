from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

WorkerState = Literal[
    "idle",
    "running",
    "waiting",
    "backoff",
    "stopped",
]

ServiceState = Literal[
    "created",
    "running",
    "stopping",
    "stopped",
]


class WorkerHealth(BaseModel):
    name: str

    state: WorkerState = "idle"

    interval_seconds: float = Field(gt=0)

    total_runs: int = Field(default=0, ge=0)
    successful_runs: int = Field(default=0, ge=0)
    failed_runs: int = Field(default=0, ge=0)

    consecutive_failures: int = Field(default=0, ge=0)

    records_written: int = Field(default=0, ge=0)

    last_started_at: datetime | None = None
    last_finished_at: datetime | None = None
    last_success_at: datetime | None = None

    last_duration_ms: float | None = None

    last_error: str | None = None

    next_delay_seconds: float | None = None


class ServiceHealth(BaseModel):
    timestamp: datetime

    state: ServiceState

    started_at: datetime | None = None

    uptime_seconds: float = Field(default=0, ge=0)

    total_workers: int = Field(ge=0)

    healthy_workers: int = Field(ge=0)

    degraded_workers: int = Field(ge=0)

    active_workers: int = Field(ge=0)

    total_records_written: int = Field(ge=0)

    workers: list[WorkerHealth]
