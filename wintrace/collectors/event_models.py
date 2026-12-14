from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

EventSeverity = Literal[
    "critical",
    "error",
    "warning",
    "information",
    "verbose",
    "unknown",
]

EventCategory = Literal[
    "application_crash",
    "application_hang",
    "unexpected_shutdown",
    "system_crash",
    "hardware_error",
    "storage_error",
    "driver_error",
    "service_failure",
    "resource_exhaustion",
    "other",
]


class WindowsEvent(BaseModel):
    channel: str
    provider: str

    event_id: int = Field(ge=0)
    record_id: int | None = Field(default=None, ge=0)

    timestamp: datetime

    level: int = Field(default=0, ge=0)
    severity: EventSeverity = "unknown"
    category: EventCategory = "other"

    message: str | None = None

    process_id: int | None = Field(default=None, ge=0)
    thread_id: int | None = Field(default=None, ge=0)

    event_data: dict[str, str] = Field(default_factory=dict)

    @property
    def identity(self) -> tuple[str, int | None, datetime]:
        return (
            self.channel,
            self.record_id,
            self.timestamp,
        )


class EventCollection(BaseModel):
    timestamp: datetime
    window_start: datetime
    window_end: datetime

    collection_duration_ms: float = Field(ge=0)

    channels: list[str]

    events: list[WindowsEvent] = Field(default_factory=list)

    failed_channels: list[str] = Field(default_factory=list)
    truncated_channels: list[str] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)


class EventFrequency(BaseModel):
    provider: str
    event_id: int
    category: EventCategory
    count: int = Field(ge=1)

    first_seen: datetime
    last_seen: datetime


class ReliabilityIncident(BaseModel):
    category: EventCategory
    timestamp: datetime

    primary_event: WindowsEvent

    related_events: list[WindowsEvent] = Field(default_factory=list)

    description: str


class ReliabilitySummary(BaseModel):
    window_start: datetime
    window_end: datetime

    total_events: int = Field(ge=0)

    critical_events: int = Field(ge=0)
    error_events: int = Field(ge=0)
    warning_events: int = Field(ge=0)

    severity_counts: dict[str, int]
    category_counts: dict[str, int]

    recurring_events: list[EventFrequency]

    incidents: list[ReliabilityIncident]

    collection_complete: bool

    warnings: list[str] = Field(default_factory=list)
