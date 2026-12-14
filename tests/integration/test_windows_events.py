import platform

import pytest

from wintrace.collectors.event_models import EventCollection
from wintrace.collectors.events import EventCollector
from wintrace.diagnostics.reliability import ReliabilityAnalyzer

pytestmark = pytest.mark.skipif(
    platform.system() != "Windows",
    reason="Requires Windows Event Log API",
)


@pytest.fixture(scope="module")
def collection() -> EventCollection:
    return EventCollector().collect(
        hours=168,
        limit_per_channel=100,
        include_information=True,
    )


def test_real_channel_access(
    collection: EventCollection,
) -> None:
    assert collection.failed_channels == []
    assert collection.channels == [
        "System",
        "Application",
    ]


def test_real_events_available(
    collection: EventCollection,
) -> None:
    if not collection.events:
        pytest.skip("No events available in the selected window")

    assert all(event.provider for event in collection.events)


def test_event_collection_limit(
    collection: EventCollection,
) -> None:
    assert len(collection.events) <= 200


def test_event_ordering(
    collection: EventCollection,
) -> None:
    timestamps = [event.timestamp for event in collection.events]

    assert timestamps == sorted(
        timestamps,
        reverse=True,
    )


def test_unique_event_identities(
    collection: EventCollection,
) -> None:
    identities = {event.identity for event in collection.events}

    assert len(identities) == len(collection.events)


def test_real_reliability_summary(
    collection: EventCollection,
) -> None:
    summary = ReliabilityAnalyzer().analyze(collection)

    assert summary.total_events == len(collection.events)

    assert sum(summary.severity_counts.values()) == summary.total_events


def test_event_json_roundtrip(
    collection: EventCollection,
) -> None:
    restored = EventCollection.model_validate_json(collection.model_dump_json())

    assert restored == collection
