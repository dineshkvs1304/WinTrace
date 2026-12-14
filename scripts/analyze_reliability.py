import json
from collections import Counter
from pathlib import Path

from wintrace.collectors.event_models import (
    EventCollection,
    ReliabilitySummary,
)


def main() -> None:
    path = Path("data/reports/reliability-report.json")

    if not path.exists():
        raise SystemExit("Run scripts.inspect_events with --export first.")

    payload = json.loads(path.read_text(encoding="utf-8"))

    collection = EventCollection.model_validate(payload["collection"])

    summary = ReliabilitySummary.model_validate(payload["reliability"])

    daily_counts = Counter(
        event.timestamp.astimezone().date().isoformat() for event in collection.events
    )

    print("===== RELIABILITY EXPERIMENT RESULTS =====")

    print(f"Events analyzed: {summary.total_events}")
    print(f"Critical events: {summary.critical_events}")
    print(f"Errors: {summary.error_events}")
    print(f"Warnings: {summary.warning_events}")

    print(f"Recurring event groups: {len(summary.recurring_events)}")

    print(f"Classified incident groups: {len(summary.incidents)}")

    print(f"Complete collection: {summary.collection_complete}")

    print("\n[DAILY EVENT DISTRIBUTION]")

    for day, count in sorted(daily_counts.items()):
        print(f"{day}: {count}")

    print("\n[TOP RECURRING EVENTS]")

    for frequency in summary.recurring_events[:5]:
        print(f"{frequency.provider} | ID={frequency.event_id} | Count={frequency.count}")

    print("\n[CLASSIFIED INCIDENTS]")

    categories = Counter(incident.category for incident in summary.incidents)

    for category, count in categories.most_common():
        print(f"{category}: {count}")

    print("\n===== RELIABILITY EXPERIMENT FINISHED =====")


if __name__ == "__main__":
    main()
