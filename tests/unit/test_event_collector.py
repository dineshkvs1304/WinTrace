from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from wintrace.collectors.event_models import WindowsEvent
from wintrace.collectors.events import (
    EventCollector,
    build_event_query,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_query_time_window() -> None:
    query = build_event_query(24)

    assert "86400000" in query
    assert "Level=1" in query
    assert "Level=2" in query
    assert "Level=3" in query
    assert "Level=4" not in query


def test_information_events() -> None:
    assert "Level=4" in build_event_query(
        24,
        include_information=True,
    )


@pytest.mark.parametrize("hours", [0, -1, 721])
def test_invalid_hours(hours: int) -> None:
    with pytest.raises(ValueError):
        build_event_query(hours)


def test_invalid_channel() -> None:
    with pytest.raises(ValueError):
        EventCollector().collect(
            channels=("Security",),
        )


def test_empty_channels() -> None:
    with pytest.raises(ValueError):
        EventCollector().collect(channels=())


@pytest.mark.parametrize("limit", [0, -1, 10001])
def test_invalid_limit(limit: int) -> None:
    with pytest.raises(ValueError):
        EventCollector().collect(limit_per_channel=limit)


def test_failed_channel() -> None:
    with patch.object(
        EventCollector,
        "_collect_channel",
        side_effect=OSError("Unavailable"),
    ):
        result = EventCollector().collect(
            channels=("System",),
        )

    assert result.failed_channels == ["System"]
    assert result.events == []
    assert result.warnings


def test_truncated_channel() -> None:
    with patch.object(
        EventCollector,
        "_collect_channel",
        return_value=([], True),
    ):
        result = EventCollector().collect(
            channels=("System",),
        )

    assert result.truncated_channels == ["System"]


def test_duplicate_events_removed() -> None:
    event = WindowsEvent(
        channel="System",
        provider="Test",
        event_id=100,
        record_id=1,
        timestamp=datetime.now(UTC),
    )

    with patch.object(
        EventCollector,
        "_collect_channel",
        return_value=([event, event], False),
    ):
        result = EventCollector().collect(
            channels=("System",),
        )

    assert len(result.events) == 1


def test_native_event_handles_closed() -> None:
    query_handle = MagicMock()
    event_handle = MagicMock()

    xml = (FIXTURES / "application_crash.xml").read_text(encoding="utf-8-sig")

    with (
        patch(
            "wintrace.collectors.events.win32evtlog.EvtQuery",
            return_value=query_handle,
        ),
        patch(
            "wintrace.collectors.events.win32evtlog.EvtNext",
            side_effect=[[event_handle], []],
        ),
        patch(
            "wintrace.collectors.events.win32evtlog.EvtRender",
            return_value=xml,
        ),
    ):
        result = EventCollector().collect(
            channels=("Application",),
        )

    assert len(result.events) == 1

    query_handle.Close.assert_called_once()
    event_handle.Close.assert_called_once()


def test_invalid_native_event_handled() -> None:
    query_handle = MagicMock()
    event_handle = MagicMock()

    with (
        patch(
            "wintrace.collectors.events.win32evtlog.EvtQuery",
            return_value=query_handle,
        ),
        patch(
            "wintrace.collectors.events.win32evtlog.EvtNext",
            side_effect=[[event_handle], []],
        ),
        patch(
            "wintrace.collectors.events.win32evtlog.EvtRender",
            return_value="<invalid",
        ),
    ):
        result = EventCollector().collect(
            channels=("Application",),
        )

    assert result.events == []
    assert result.warnings

    query_handle.Close.assert_called_once()
    event_handle.Close.assert_called_once()
