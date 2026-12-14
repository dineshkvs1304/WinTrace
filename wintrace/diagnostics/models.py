from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["information", "warning", "critical"]

DiagnosticCategory = Literal[
    "cpu",
    "memory",
    "storage",
    "disk_io",
    "power",
    "reliability",
]


class DiagnosticEvidence(BaseModel):
    metric: str

    observed_value: float

    threshold: float | None = None

    unit: str

    sample_count: int = Field(default=1, ge=1)

    matching_samples: int | None = Field(default=None, ge=0)

    matching_fraction: float | None = Field(default=None, ge=0, le=1)


class RelatedProcess(BaseModel):
    pid: int = Field(ge=0)

    name: str

    create_time: float = Field(ge=0)

    metric: str

    observed_value: float = Field(ge=0)

    unit: str

    timestamp: datetime


class RelatedEvent(BaseModel):
    provider: str

    event_id: int

    category: str

    timestamp: datetime


class DiagnosticFinding(BaseModel):
    code: str

    category: DiagnosticCategory

    severity: Severity

    title: str

    description: str

    window_start: datetime

    window_end: datetime

    evidence: list[DiagnosticEvidence] = Field(default_factory=list)

    related_processes: list[RelatedProcess] = Field(default_factory=list)

    related_events: list[RelatedEvent] = Field(default_factory=list)

    limitations: list[str] = Field(default_factory=list)


class DiagnosticReport(BaseModel):
    timestamp: datetime

    window_start: datetime

    window_end: datetime

    duration_seconds: float = Field(ge=0)

    analysis_duration_ms: float = Field(ge=0)

    system_samples: int = Field(ge=0)

    process_samples: int = Field(ge=0)

    power_samples: int = Field(ge=0)

    events_examined: int = Field(ge=0)

    sufficient_system_data: bool

    overall_severity: Severity

    critical_count: int = Field(ge=0)

    warning_count: int = Field(ge=0)

    information_count: int = Field(ge=0)

    findings: list[DiagnosticFinding]

    warnings: list[str] = Field(default_factory=list)
