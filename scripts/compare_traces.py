import json

from wintrace.config import settings
from wintrace.tracing.models import CpuExperimentResult


def main() -> None:
    experiments: list[CpuExperimentResult] = []

    for path in settings.report_dir.glob("trace-*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))

        if payload.get("experiment") is not None:
            experiments.append(CpuExperimentResult.model_validate(payload["experiment"]))

    if not experiments:
        raise SystemExit("No experiment reports found")

    experiments.sort(key=lambda item: item.worker_count)

    print("===== CPU TRACE EXPERIMENT COMPARISON =====")

    print(
        f"{'Workers':>8}{'Baseline':>12}{'Workload':>12}{'Recovery':>12}{'Peak':>10}{'ETL MiB':>12}"
    )

    for result in experiments:
        size = (result.trace_session.trace_size_bytes or 0) / 1024**2

        print(
            f"{result.worker_count:>8}"
            f"{result.baseline_cpu_percent:>11.2f}%"
            f"{result.workload_cpu_percent:>11.2f}%"
            f"{result.recovery_cpu_percent:>11.2f}%"
            f"{result.peak_cpu_percent:>9.2f}%"
            f"{size:>12.2f}"
        )

    print(f"\nExperiments analyzed: {len(experiments)}")

    print("Measurements are observational and may vary with background system activity.")

    print("===== COMPARISON FINISHED =====")


if __name__ == "__main__":
    main()
