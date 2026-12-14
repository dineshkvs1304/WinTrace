import json

from wintrace.config import settings
from wintrace.storage.store import TelemetryStore
from wintrace.tracing.models import (
    CpuExperimentResult,
    TraceAnalysis,
)


def main() -> None:
    store = TelemetryStore()

    existing = {
        (
            item.source_file,
            item.timestamp,
        )
        for item in store.traces.recent_analyses(limit=100000)
    }

    analyses_inserted = 0
    experiments_inserted = 0

    reports = sorted(settings.report_dir.glob("trace-*.json"))

    print("===== ETW REPORT IMPORT =====")

    for path in reports:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))

        analysis = TraceAnalysis.model_validate(payload["analysis"])

        key = (
            analysis.source_file,
            analysis.timestamp,
        )

        if key not in existing:
            store.traces.insert_analysis(analysis)

            existing.add(key)

            analyses_inserted += 1

        if payload.get("experiment") is not None:
            experiment = CpuExperimentResult.model_validate(payload["experiment"])

            if store.traces.insert_experiment(experiment):
                experiments_inserted += 1

        print(f"Processed: {path.name}")

    print(f"\nReports found: {len(reports)}")
    print(f"New analyses: {analyses_inserted}")
    print(f"New experiments: {experiments_inserted}")

    print("\n===== TRACE REPORT IMPORT FINISHED =====")


if __name__ == "__main__":
    main()
