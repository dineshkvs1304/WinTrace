from datetime import UTC, datetime
from xml.etree import ElementTree

from wintrace.collectors.event_models import WindowsEvent
from wintrace.diagnostics.event_classifier import (
    classify_event,
    classify_severity,
)

NAMESPACE = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}


class EventParseError(ValueError):
    """Raised when a Windows event cannot be parsed."""


def optional_number(value: str | None) -> int | None:
    if value is None:
        return None

    try:
        number = int(value)

    except ValueError:
        return None

    return number if number >= 0 else None


def parse_timestamp(value: str) -> datetime:
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))

    except ValueError as error:
        raise EventParseError("Invalid event timestamp") from error

    if timestamp.tzinfo is None:
        raise EventParseError("Event timestamp has no timezone")

    return timestamp.astimezone(UTC)


def parse_event_xml(
    xml: str,
    message: str | None = None,
) -> WindowsEvent:
    try:
        root = ElementTree.fromstring(xml)

    except ElementTree.ParseError as error:
        raise EventParseError("Invalid event XML") from error

    system = root.find("e:System", NAMESPACE)

    if system is None:
        raise EventParseError("Event does not contain a System element")

    provider_element = system.find("e:Provider", NAMESPACE)

    time_element = system.find("e:TimeCreated", NAMESPACE)

    if provider_element is None or time_element is None:
        raise EventParseError("Event provider or timestamp is missing")

    provider = provider_element.get("Name", "").strip()

    raw_timestamp = time_element.get("SystemTime", "")

    event_id = optional_number(system.findtext("e:EventID", namespaces=NAMESPACE))

    channel = system.findtext("e:Channel", namespaces=NAMESPACE)

    if not provider or event_id is None or not channel:
        raise EventParseError("Event identity is incomplete")

    level = optional_number(system.findtext("e:Level", namespaces=NAMESPACE)) or 0

    record_id = optional_number(
        system.findtext(
            "e:EventRecordID",
            namespaces=NAMESPACE,
        )
    )

    execution = system.find("e:Execution", NAMESPACE)

    process_id = None
    thread_id = None

    if execution is not None:
        process_id = optional_number(execution.get("ProcessID"))

        thread_id = optional_number(execution.get("ThreadID"))

    event_data: dict[str, str] = {}

    elements = root.findall(
        "e:EventData/e:Data",
        NAMESPACE,
    )

    for index, element in enumerate(elements):
        name = element.get("Name") or f"Data{index}"

        if name in event_data:
            name = f"{name}_{index}"

        event_data[name] = (element.text or "")[:4096]

    return WindowsEvent(
        channel=channel,
        provider=provider,
        event_id=event_id,
        record_id=record_id,
        timestamp=parse_timestamp(raw_timestamp),
        level=level,
        severity=classify_severity(level),
        category=classify_event(provider, event_id),
        message=message[:8192] if message else None,
        process_id=process_id,
        thread_id=thread_id,
        event_data=event_data,
    )
