import time
from datetime import UTC, datetime

from wintrace.collectors.power import PowerCollector
from wintrace.collectors.processes import ProcessCollector
from wintrace.collectors.system import SystemCollector
from wintrace.config import settings
from wintrace.diagnostics.recommendations import RecommendationEngine
from wintrace.storage.models import SystemHistoryPoint


def main() -> None:
    settings.prepare_directories()

    system = SystemCollector()
    processes = ProcessCollector()

    system.collect()
    processes.collect()

    history: list[SystemHistoryPoint] = []

    print("===== WINTRACE OPTIMIZATION ANALYSIS =====")
    print("\nCollecting Windows telemetry...")

    for index in range(10):
        time.sleep(1)

        latest = system.collect()

        history.append(
            SystemHistoryPoint(
                timestamp=latest.timestamp,
                cpu_percent=latest.cpu.utilization_percent,
                memory_percent=latest.memory.utilization_percent,
                memory_used_bytes=latest.memory.used_bytes,
                process_count=latest.system.process_count,
                disk_read_bps=(
                    latest.disk_io.read_bytes_per_second if latest.disk_io is not None else None
                ),
                disk_write_bps=(
                    latest.disk_io.write_bytes_per_second if latest.disk_io is not None else None
                ),
                network_sent_bps=(
                    latest.network.sent_bytes_per_second if latest.network is not None else None
                ),
                network_received_bps=(
                    latest.network.received_bytes_per_second if latest.network is not None else None
                ),
            )
        )

        print(
            f"Sample {index + 1}/10 | "
            f"CPU={latest.cpu.utilization_percent:.1f}% | "
            f"RAM={latest.memory.utilization_percent:.1f}%"
        )

    process_snapshot = processes.collect()
    power_snapshot = PowerCollector().collect()
    latest = system.collect()

    report = RecommendationEngine().generate(
        latest=latest,
        history=history,
        processes=process_snapshot,
        power=power_snapshot,
    )

    print("\n===== OPTIMIZATION RECOMMENDATIONS =====")
    print(f"Recommendations: {report.total_recommendations}")

    if not report.recommendations:
        print("No optimization recommendations triggered by current telemetry.")

    for index, recommendation in enumerate(
        report.recommendations,
        start=1,
    ):
        print(f"\n{index}. [{recommendation.priority.upper()}] {recommendation.title}")

        print(f"Category: {recommendation.category}")

        print("Evidence:")

        for evidence in recommendation.evidence:
            print(f"  - {evidence}")

        print(f"Action: {recommendation.action}")
        print(f"Expected benefit: {recommendation.expected_benefit}")

    for warning in report.warnings:
        print(f"\nNote: {warning}")

    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

    output = settings.report_dir / f"recommendations-{timestamp}.json"

    output.write_text(
        report.model_dump_json(indent=2),
        encoding="utf-8",
    )

    print(f"\nReport saved: {output}")
    print("\n===== OPTIMIZATION ANALYSIS FINISHED =====")


if __name__ == "__main__":
    main()
