from datetime import UTC, datetime, timedelta

import pytest

from wintrace.collectors.event_models import (
    EventCollection,
    WindowsEvent,
)
from wintrace.diagnostics.event_classifier import (
    classify_event,
    classify_severity,
)
from wintrace.diagnostics.reliability import (
    ReliabilityAnalyzer,
    correlate_incidents,
    find_recurring_events,
)

BASE_TIME = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)


def make_event(
    provider: str,
    event_id: int,
    record_id: int,
    seconds: int = 0,
    level: int = 2,
) -> WindowsEvent:
    return WindowsEvent(
        channel="System",
        provider=provider,
        event_id=event_id,
        record_id=record_id,
        timestamp=(BASE_TIME + timedelta(seconds=seconds)),
        level=level,
        severity=classify_severity(level),
        category=classify_event(provider, event_id),
    )


def make_collection(
    events: list[WindowsEvent],
) -> EventCollection:
    return EventCollection(
        timestamp=BASE_TIME,
        window_start=BASE_TIME - timedelta(days=1),
        window_end=BASE_TIME + timedelta(hours=1),
        collection_duration_ms=100,
        channels=["System"],
        events=events,
    )


def test_empty_reliability_analysis() -> None:
    result = ReliabilityAnalyzer().analyze(make_collection([]))

    assert result.total_events == 0
    assert result.incidents == []
    assert result.collection_complete


def test_severity_counts() -> None:
    events = [
        make_event("Test", 1, 1, level=1),
        make_event("Test", 2, 2, level=2),
        make_event("Test", 3, 3, level=3),
    ]

    result = ReliabilityAnalyzer().analyze(make_collection(events))

    assert result.critical_events == 1
    assert result.error_events == 1
    assert result.warning_events == 1


def test_recurring_events() -> None:
    events = [
        make_event("disk", 7, 1),
        make_event("disk", 7, 2, seconds=60),
        make_event("disk", 7, 3, seconds=120),
    ]

    result = find_recurring_events(events)

    assert len(result) == 1
    assert result[0].count == 3
    assert result[0].category == "storage_error"


def test_single_event_not_recurring() -> None:
    assert (
        find_recurring_events(
            [
                make_event("disk", 7, 1),
            ]
        )
        == []
    )


def test_provider_identity() -> None:
    events = [
        make_event("ProviderA", 1000, 1),
        make_event("ProviderB", 1000, 2),
    ]

    assert find_recurring_events(events) == []


def test_shutdown_correlation() -> None:
    events = [
        make_event(
            "Microsoft-Windows-Kernel-Power",
            41,
            1,
        ),
        make_event(
            "EventLog",
            6008,
            2,
            seconds=30,
        ),
    ]

    incidents = correlate_incidents(events)

    assert len(incidents) == 1
    assert len(incidents[0].related_events) == 1


def test_events_outside_correlation_window() -> None:
    events = [
        make_event("disk", 7, 1),
        make_event("disk", 7, 2, seconds=600),
    ]

    assert len(correlate_incidents(events)) == 2


def test_unrelated_events_not_grouped() -> None:
    events = [
        make_event("disk", 7, 1),
        make_event("Application Error", 1000, 2),
    ]

    assert len(correlate_incidents(events)) == 2


def test_unknown_event_not_incident() -> None:
    events = [
        make_event("DistributedCOM", 10016, 1),
    ]

    assert correlate_incidents(events) == []


def test_incomplete_collection() -> None:
    collection = make_collection([])

    collection.failed_channels.append("System")

    result = ReliabilityAnalyzer().analyze(collection)

    assert result.collection_complete is False
    assert result.warnings


def test_truncated_collection() -> None:
    collection = make_collection([])

    collection.truncated_channels.append("System")

    result = ReliabilityAnalyzer().analyze(collection)

    assert result.collection_complete is False


def test_invalid_correlation_window() -> None:
    with pytest.raises(ValueError):
        correlate_incidents([], window_seconds=0)


def test_invalid_recurrence_threshold() -> None:
    with pytest.raises(ValueError):
        find_recurring_events([], minimum_count=1)
