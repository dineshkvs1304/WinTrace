from collections import Counter, defaultdict
from datetime import timedelta

from wintrace.collectors.event_models import (
    EventCollection,
    EventFrequency,
    ReliabilityIncident,
    ReliabilitySummary,
    WindowsEvent,
)

INCIDENT_DESCRIPTIONS = {
    "unexpected_shutdown": ("Windows recorded an unexpected shutdown or restart."),
    "system_crash": ("Windows recorded a system crash or bugcheck."),
    "hardware_error": ("Windows reported a hardware-related error."),
    "storage_error": ("Windows reported a storage-related problem."),
    "resource_exhaustion": ("Windows reported resource exhaustion."),
    "application_crash": ("Windows recorded an application crash."),
    "application_hang": ("Windows recorded an unresponsive application."),
    "driver_error": ("Windows recorded a driver-related problem."),
    "service_failure": ("Windows recorded a service failure."),
}


def find_recurring_events(
    events: list[WindowsEvent],
    minimum_count: int = 2,
) -> list[EventFrequency]:
    if minimum_count < 2:
        raise ValueError("Minimum recurrence count must be at least two")

    groups: dict[
        tuple[str, int],
        list[WindowsEvent],
    ] = defaultdict(list)

    for event in events:
        key = (
            event.provider.casefold(),
            event.event_id,
        )

        groups[key].append(event)

    frequencies: list[EventFrequency] = []

    for group in groups.values():
        if len(group) < minimum_count:
            continue

        first = min(
            group,
            key=lambda event: event.timestamp,
        )

        last = max(
            group,
            key=lambda event: event.timestamp,
        )

        frequencies.append(
            EventFrequency(
                provider=first.provider,
                event_id=first.event_id,
                category=first.category,
                count=len(group),
                first_seen=first.timestamp,
                last_seen=last.timestamp,
            )
        )

    return sorted(
        frequencies,
        key=lambda item: (
            -item.count,
            item.provider.casefold(),
            item.event_id,
        ),
    )


def correlate_incidents(
    events: list[WindowsEvent],
    window_seconds: int = 120,
) -> list[ReliabilityIncident]:
    if not 1 <= window_seconds <= 3600:
        raise ValueError("Correlation window must be between 1 and 3600 seconds")

    window = timedelta(seconds=window_seconds)

    candidates = sorted(
        (event for event in events if event.category in INCIDENT_DESCRIPTIONS),
        key=lambda event: event.timestamp,
    )

    incidents: list[ReliabilityIncident] = []

    consumed: set[tuple[str, int | None, object]] = set()

    for primary in candidates:
        if primary.identity in consumed:
            continue

        related: list[WindowsEvent] = []

        for candidate in candidates:
            if candidate.identity == primary.identity:
                continue

            if candidate.identity in consumed:
                continue

            difference = candidate.timestamp - primary.timestamp

            if not timedelta(0) <= difference <= window:
                continue

            shutdown_pair = primary.category in {
                "unexpected_shutdown",
                "system_crash",
            } and candidate.category in {"unexpected_shutdown", "system_crash"}

            same_provider = primary.provider.casefold() == candidate.provider.casefold()

            same_event = primary.event_id == candidate.event_id

            if shutdown_pair or (
                same_provider and same_event and primary.category == candidate.category
            ):
                related.append(candidate)

                consumed.add(candidate.identity)

        consumed.add(primary.identity)

        incidents.append(
            ReliabilityIncident(
                category=primary.category,
                timestamp=primary.timestamp,
                primary_event=primary,
                related_events=related,
                description=(
                    INCIDENT_DESCRIPTIONS[primary.category]
                    + " Related events are temporal associations,"
                    " not confirmed root causes."
                ),
            )
        )

    return sorted(
        incidents,
        key=lambda incident: incident.timestamp,
        reverse=True,
    )


class ReliabilityAnalyzer:
    def analyze(
        self,
        collection: EventCollection,
    ) -> ReliabilitySummary:
        severity_counts: Counter[str] = Counter(event.severity for event in collection.events)

        category_counts: Counter[str] = Counter(event.category for event in collection.events)

        complete = not (
            collection.failed_channels or collection.truncated_channels or collection.warnings
        )

        warnings = list(collection.warnings)

        if not complete:
            warnings.append("Reliability results use incomplete event data.")

        return ReliabilitySummary(
            window_start=collection.window_start,
            window_end=collection.window_end,
            total_events=len(collection.events),
            critical_events=severity_counts["critical"],
            error_events=severity_counts["error"],
            warning_events=severity_counts["warning"],
            severity_counts=dict(severity_counts),
            category_counts=dict(category_counts),
            recurring_events=find_recurring_events(collection.events),
            incidents=correlate_incidents(collection.events),
            collection_complete=complete,
            warnings=warnings,
        )
