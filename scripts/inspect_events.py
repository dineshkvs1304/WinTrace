import argparse
from pathlib import Path

from wintrace.collectors.events import EventCollector
from wintrace.diagnostics.reliability import ReliabilityAnalyzer
from wintrace.reports.event_report import (
    export_event_csv,
    export_reliability_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Windows reliability events.")

    parser.add_argument(
        "--hours",
        type=int,
        default=24,
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=500,
    )

    parser.add_argument(
        "--include-information",
        action="store_true",
    )

    parser.add_argument(
        "--export",
        action="store_true",
    )

    args = parser.parse_args()

    if not 1 <= args.hours <= 720:
        parser.error("--hours must be between 1 and 720")

    if not 1 <= args.limit <= 10000:
        parser.error("--limit must be between 1 and 10000")

    collection = EventCollector().collect(
        hours=args.hours,
        limit_per_channel=args.limit,
        include_information=args.include_information,
    )

    summary = ReliabilityAnalyzer().analyze(collection)

    print("\n===== WINTRACE RELIABILITY ANALYSIS =====")

    print(f"Analysis window: {args.hours} hours")
    print(f"Channels: {', '.join(collection.channels)}")

    print(f"Collection latency: {collection.collection_duration_ms:.2f} ms")

    print(f"Total events: {summary.total_events}")
    print(f"Critical events: {summary.critical_events}")
    print(f"Error events: {summary.error_events}")
    print(f"Warning events: {summary.warning_events}")

    print(f"Collection complete: {summary.collection_complete}")

    print("\n[EVENT CATEGORIES]")

    for category, count in sorted(
        summary.category_counts.items(),
        key=lambda item: -item[1],
    ):
        print(f"{category}: {count}")

    print("\n[RECURRING EVENTS]")

    for frequency in summary.recurring_events[:10]:
        print(
            f"{frequency.provider} | "
            f"ID={frequency.event_id} | "
            f"Count={frequency.count} | "
            f"{frequency.category}"
        )

    if not summary.recurring_events:
        print("No recurring events found.")

    print("\n[RELIABILITY INCIDENTS]")

    for incident in summary.incidents[:10]:
        print(
            f"{incident.timestamp.isoformat()} | "
            f"{incident.category} | "
            f"ID={incident.primary_event.event_id} | "
            f"Related={len(incident.related_events)}"
        )

    if not summary.incidents:
        print("No classified reliability incidents found.")

    print("\n[RECENT EVENTS]")

    for event in collection.events[:10]:
        print(
            f"{event.timestamp.isoformat()} | "
            f"{event.severity.upper()} | "
            f"{event.provider} | "
            f"ID={event.event_id}"
        )

    if summary.warnings:
        print("\n[WARNINGS]")

        for warning in summary.warnings:
            print(warning)

    if args.export:
        directory = Path("data/reports")

        json_path = export_reliability_json(
            collection,
            summary,
            directory / "reliability-report.json",
        )

        csv_path = export_event_csv(
            collection,
            directory / "windows-events.csv",
        )

        print(f"\nJSON report: {json_path}")
        print(f"CSV report: {csv_path}")

    print("\n===== RELIABILITY ANALYSIS FINISHED =====")


if __name__ == "__main__":
    main()
