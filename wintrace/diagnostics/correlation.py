from datetime import datetime, timedelta

from wintrace.collectors.event_models import WindowsEvent
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.models import (
    DiagnosticEvidence,
    DiagnosticFinding,
    RelatedEvent,
    Severity,
)

RELATED_CATEGORIES = {
    "cpu": {"resource_exhaustion"},
    "memory": {"resource_exhaustion"},
    "storage": {"storage_error"},
    "disk_io": {"storage_error"},
    "power": {"unexpected_shutdown"},
}


def correlate_events(
    finding: DiagnosticFinding,
    events: list[WindowsEvent],
    config: DiagnosticConfig,
) -> list[RelatedEvent]:
    categories = RELATED_CATEGORIES.get(finding.category, set())

    tolerance = timedelta(seconds=config.correlation_window_seconds)

    start = finding.window_start - tolerance
    end = finding.window_end + tolerance

    matching = [
        event
        for event in events
        if event.category in categories and start <= event.timestamp <= end
    ]

    matching.sort(
        key=lambda event: event.timestamp,
        reverse=True,
    )

    return [
        RelatedEvent(
            provider=event.provider,
            event_id=event.event_id,
            category=event.category,
            timestamp=event.timestamp,
        )
        for event in matching[:10]
    ]


def detect_reliability_conditions(
    events: list[WindowsEvent],
    start: datetime,
    end: datetime,
) -> list[DiagnosticFinding]:
    relevant = [
        event
        for event in events
        if start <= event.timestamp <= end
        and event.category != "other"
        and event.severity in {"critical", "error", "warning"}
    ]

    if not relevant:
        return []

    severity: Severity = (
        "critical" if any(event.severity == "critical" for event in relevant) else "warning"
    )

    return [
        DiagnosticFinding(
            code="WINDOWS_RELIABILITY_EVENTS",
            category="reliability",
            severity=severity,
            title="Windows reliability events observed",
            description=(
                "Recognized reliability-related events occurred within the observation window."
            ),
            window_start=start,
            window_end=end,
            evidence=[
                DiagnosticEvidence(
                    metric="reliability_event_count",
                    observed_value=float(len(relevant)),
                    unit="events",
                )
            ],
            related_events=[
                RelatedEvent(
                    provider=event.provider,
                    event_id=event.event_id,
                    category=event.category,
                    timestamp=event.timestamp,
                )
                for event in relevant[:10]
            ],
            limitations=[
                "Temporal association does not establish causation.",
            ],
        )
    ]
