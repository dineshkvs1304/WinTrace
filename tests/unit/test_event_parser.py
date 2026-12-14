from datetime import UTC
from pathlib import Path

import pytest

from wintrace.collectors.event_parser import (
    EventParseError,
    optional_number,
    parse_event_xml,
    parse_timestamp,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def load_crash_xml() -> str:
    return (FIXTURES / "application_crash.xml").read_text(encoding="utf-8-sig")


def test_application_crash() -> None:
    event = parse_event_xml(load_crash_xml())

    assert event.event_id == 1000
    assert event.provider == "Application Error"
    assert event.category == "application_crash"
    assert event.severity == "error"
    assert event.record_id == 100


def test_execution_information() -> None:
    event = parse_event_xml(load_crash_xml())

    assert event.process_id == 2000
    assert event.thread_id == 3000


def test_event_data() -> None:
    event = parse_event_xml(load_crash_xml())

    assert event.event_data["AppName"] == "test-app.exe"
    assert event.event_data["ExceptionCode"] == "c0000005"


def test_timestamp_timezone() -> None:
    event = parse_event_xml(load_crash_xml())

    assert event.timestamp.tzinfo == UTC
    assert event.timestamp.microsecond == 123456


def test_shutdown_event() -> None:
    xml = (FIXTURES / "unexpected_shutdown.xml").read_text(encoding="utf-8-sig")

    event = parse_event_xml(xml)

    assert event.category == "unexpected_shutdown"
    assert event.severity == "critical"
    assert event.process_id is None


def test_invalid_xml() -> None:
    with pytest.raises(EventParseError):
        parse_event_xml("<invalid")


def test_missing_system() -> None:
    with pytest.raises(EventParseError):
        parse_event_xml("<Event/>")


def test_missing_provider() -> None:
    xml = load_crash_xml().replace(
        '<Provider Name="Application Error"/>',
        "",
    )

    with pytest.raises(EventParseError):
        parse_event_xml(xml)


def test_missing_event_id() -> None:
    xml = load_crash_xml().replace(
        "<EventID>1000</EventID>",
        "",
    )

    with pytest.raises(EventParseError):
        parse_event_xml(xml)


def test_invalid_timestamp() -> None:
    with pytest.raises(EventParseError):
        parse_timestamp("invalid")


def test_naive_timestamp() -> None:
    with pytest.raises(EventParseError):
        parse_timestamp("2026-12-14T10:30:00")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("100", 100),
        ("0", 0),
        ("-1", None),
        ("invalid", None),
        (None, None),
    ],
)
def test_optional_number(
    value: str | None,
    expected: int | None,
) -> None:
    assert optional_number(value) == expected


def test_message_length_limit() -> None:
    event = parse_event_xml(
        load_crash_xml(),
        message="x" * 10000,
    )

    assert event.message is not None
    assert len(event.message) == 8192


def test_duplicate_event_data_names() -> None:
    xml = load_crash_xml().replace(
        "</EventData>",
        '<Data Name="AppName">second.exe</Data></EventData>',
    )

    event = parse_event_xml(xml)

    assert event.event_data["AppName"] == "test-app.exe"
    assert event.event_data["AppName_3"] == "second.exe"
