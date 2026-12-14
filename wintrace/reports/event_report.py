import csv
import json
from pathlib import Path

from wintrace.collectors.event_models import (
    EventCollection,
    ReliabilitySummary,
)


def export_event_csv(
    collection: EventCollection,
    path: Path,
) -> Path:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fields = [
        "timestamp",
        "channel",
        "provider",
        "event_id",
        "record_id",
        "severity",
        "category",
    ]

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()

        for event in collection.events:
            writer.writerow(
                {
                    "timestamp": event.timestamp.isoformat(),
                    "channel": event.channel,
                    "provider": event.provider,
                    "event_id": event.event_id,
                    "record_id": event.record_id,
                    "severity": event.severity,
                    "category": event.category,
                }
            )

    return path


def export_reliability_json(
    collection: EventCollection,
    summary: ReliabilitySummary,
    path: Path,
) -> Path:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "collection": collection.model_dump(mode="json"),
        "reliability": summary.model_dump(mode="json"),
    }

    path.write_text(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return path
