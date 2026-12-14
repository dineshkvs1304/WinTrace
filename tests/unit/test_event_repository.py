from datetime import UTC, datetime, timedelta

from wintrace.collectors.event_models import WindowsEvent
from wintrace.storage.event_repository import event_key
from wintrace.storage.store import TelemetryStore


def make_event(
    record_id: int = 100,
) -> WindowsEvent:
    return WindowsEvent(
        channel="System",
        provider="disk",
        event_id=7,
        record_id=record_id,
        timestamp=datetime.now(UTC),
        level=2,
        severity="error",
        category="storage_error",
    )


def test_event_key_stable() -> None:
    event = make_event()

    assert event_key(event) == event_key(event)


def test_event_key_distinct() -> None:
    event = make_event()

    second = event.model_copy(update={"record_id": 101})

    assert event_key(event) != event_key(second)


def test_insert_events(
    store: TelemetryStore,
) -> None:
    assert store.events.insert_many([make_event()]) == 1


def test_duplicate_events(
    store: TelemetryStore,
) -> None:
    event = make_event()

    assert store.events.insert_many([event, event]) == 1

    assert store.events.insert_many([event]) == 0


def test_empty_events(
    store: TelemetryStore,
) -> None:
    assert store.events.insert_many([]) == 0


def test_event_roundtrip(
    store: TelemetryStore,
) -> None:
    event = make_event()

    store.events.insert_many([event])

    history = store.events.history(
        event.timestamp - timedelta(minutes=1),
        event.timestamp + timedelta(minutes=1),
    )

    assert history == [event]


def test_category_filter(
    store: TelemetryStore,
) -> None:
    event = make_event()

    store.events.insert_many([event])

    history = store.events.history(
        event.timestamp - timedelta(minutes=1),
        event.timestamp + timedelta(minutes=1),
        category="application_crash",
    )

    assert history == []


def test_category_counts(
    store: TelemetryStore,
) -> None:
    store.events.insert_many(
        [
            make_event(100),
            make_event(101),
        ]
    )

    assert store.events.category_counts() == {"storage_error": 2}
