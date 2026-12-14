import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from wintrace.collectors.event_models import (
    EventCollection,
    WindowsEvent,
)
from wintrace.diagnostics.reliability import ReliabilityAnalyzer
from wintrace.reports.event_report import (
    export_event_csv,
    export_reliability_json,
)


def make_collection() -> EventCollection:
    now = datetime.now(UTC)

    return EventCollection(
        timestamp=now,
        window_start=now - timedelta(days=1),
        window_end=now,
        collection_duration_ms=50,
        channels=["System"],
        events=[
            WindowsEvent(
                channel="System",
                provider="disk",
                event_id=7,
                record_id=100,
                timestamp=now,
                severity="error",
                category="storage_error",
            )
        ],
    )


def test_csv_export(tmp_path: Path) -> None:
    path = export_event_csv(
        make_collection(),
        tmp_path / "reports" / "events.csv",
    )

    with path.open(
        encoding="utf-8",
        newline="",
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["provider"] == "disk"
    assert rows[0]["event_id"] == "7"


def test_json_export(tmp_path: Path) -> None:
    collection = make_collection()

    summary = ReliabilityAnalyzer().analyze(collection)

    path = export_reliability_json(
        collection,
        summary,
        tmp_path / "reports" / "report.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["reliability"]["total_events"] == 1

    assert payload["collection"]["events"][0]["event_id"] == 7


def test_empty_csv_export(tmp_path: Path) -> None:
    collection = make_collection()
    collection.events.clear()

    path = export_event_csv(
        collection,
        tmp_path / "empty.csv",
    )

    with path.open(
        encoding="utf-8",
        newline="",
    ) as file:
        rows = list(csv.DictReader(file))

    assert rows == []
