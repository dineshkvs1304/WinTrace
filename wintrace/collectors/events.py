import logging
import time
from datetime import UTC, datetime, timedelta

import pywintypes
import win32evtlog

from wintrace.collectors.event_models import (
    EventCollection,
    WindowsEvent,
)
from wintrace.collectors.event_parser import (
    EventParseError,
    parse_event_xml,
)

logger = logging.getLogger(__name__)

ALLOWED_CHANNELS = frozenset(
    {
        "System",
        "Application",
    }
)

ERROR_NO_MORE_ITEMS = 259


def build_event_query(
    hours: int,
    include_information: bool = False,
) -> str:
    if not 1 <= hours <= 720:
        raise ValueError("Hours must be between 1 and 720")

    milliseconds = hours * 60 * 60 * 1000

    levels = "Level=1 or Level=2 or Level=3"

    if include_information:
        levels += " or Level=4"

    return f"*[System[({levels}) and TimeCreated[timediff(@SystemTime) <= {milliseconds}]]]"


class EventCollector:
    """Reads Windows events without modifying event logs."""

    def _collect_channel(
        self,
        channel: str,
        query: str,
        limit: int,
        warnings: list[str],
    ) -> tuple[list[WindowsEvent], bool]:
        events: list[WindowsEvent] = []

        query_handle = win32evtlog.EvtQuery(
            channel,
            (win32evtlog.EvtQueryChannelPath | win32evtlog.EvtQueryReverseDirection),
            query,
        )

        inspected = 0
        truncated = False

        try:
            while inspected <= limit:
                batch_size = min(
                    32,
                    limit + 1 - inspected,
                )

                try:
                    handles = win32evtlog.EvtNext(
                        query_handle,
                        batch_size,
                        5000,
                    )

                except pywintypes.error as error:
                    if error.winerror == ERROR_NO_MORE_ITEMS:
                        break

                    raise

                if not handles:
                    break

                for handle in handles:
                    try:
                        inspected += 1

                        if inspected > limit:
                            truncated = True
                            continue

                        xml = win32evtlog.EvtRender(
                            handle,
                            win32evtlog.EvtRenderEventXml,
                        )

                        if not isinstance(xml, str):
                            raise EventParseError("Event XML is not text")

                        event = parse_event_xml(xml)

                        events.append(event)

                    except (
                        EventParseError,
                        pywintypes.error,
                    ) as error:
                        warnings.append(f"{channel}: an event could not be read")

                        logger.debug(
                            "Event parsing failed: %s",
                            error,
                        )

                    finally:
                        handle.Close()  # type: ignore[attr-defined]

                if truncated:
                    break

        finally:
            query_handle.Close()  # type: ignore[attr-defined]

        return events, truncated

    def collect(
        self,
        hours: int = 24,
        limit_per_channel: int = 500,
        channels: tuple[str, ...] = (
            "System",
            "Application",
        ),
        include_information: bool = False,
    ) -> EventCollection:
        if not 1 <= limit_per_channel <= 10000:
            raise ValueError("Channel limit must be between 1 and 10000")

        if not channels:
            raise ValueError("At least one channel is required")

        if any(channel not in ALLOWED_CHANNELS for channel in channels):
            raise ValueError("Unsupported Windows Event Log channel")

        query = build_event_query(
            hours,
            include_information,
        )

        started = time.monotonic()
        timestamp = datetime.now(UTC)

        warnings: list[str] = []
        failed_channels: list[str] = []
        truncated_channels: list[str] = []

        unique_events: dict[
            tuple[str, int | None, datetime],
            WindowsEvent,
        ] = {}

        for channel in dict.fromkeys(channels):
            try:
                events, truncated = self._collect_channel(
                    channel,
                    query,
                    limit_per_channel,
                    warnings,
                )

            except (pywintypes.error, OSError) as error:
                failed_channels.append(channel)

                warnings.append(f"Could not read {channel} event log")

                logger.debug(
                    "Event channel failed: %s",
                    error,
                )

                continue

            if truncated:
                truncated_channels.append(channel)

                warnings.append(f"{channel} reached its collection limit")

            for event in events:
                unique_events[event.identity] = event

        events = sorted(
            unique_events.values(),
            key=lambda event: event.timestamp,
            reverse=True,
        )

        return EventCollection(
            timestamp=timestamp,
            window_start=(timestamp - timedelta(hours=hours)),
            window_end=timestamp,
            collection_duration_ms=(time.monotonic() - started) * 1000,
            channels=list(dict.fromkeys(channels)),
            events=events,
            failed_channels=failed_channels,
            truncated_channels=truncated_channels,
            warnings=warnings,
        )
