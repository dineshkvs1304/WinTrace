import argparse
import shutil
from pathlib import Path

from wintrace.config import settings
from wintrace.reports.trace_report import export_trace_report
from wintrace.tracing.analyzer import TraceAnalyzer
from wintrace.tracing.converter import TraceConverter
from wintrace.tracing.experiment import CpuTraceExperiment
from wintrace.tracing.models import TraceAnalysis


def print_analysis(analysis: TraceAnalysis) -> None:
    print("\n===== ETW TRACE ANALYSIS =====")

    print(f"Events analyzed: {analysis.total_events:,}")
    print(f"Unique event types: {analysis.unique_event_types:,}")

    print(f"CSV size: {analysis.source_size_bytes / 1024**2:.2f} MiB")

    print(f"Analysis duration: {analysis.analysis_duration_ms:.2f} ms")

    print("\n[TOP PROVIDER OR EVENT GROUPS]")

    for item in analysis.provider_counts[:10]:
        print(f"{item.name} | Count={item.count:,} | {item.percentage:.2f}%")

    print("\n[TOP EVENT TYPES]")

    for item in analysis.event_type_counts[:10]:
        print(f"{item.name} | Count={item.count:,}")

    for warning in analysis.warnings:
        print(f"Warning: {warning}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Record and analyze a Windows CPU trace.")

    parser.add_argument("--workers", type=int, default=2)

    parser.add_argument("--duration", type=int, default=10)

    args = parser.parse_args()

    if not 1 <= args.workers <= 4:
        parser.error("--workers must be between 1 and 4")

    if not 1 <= args.duration <= 30:
        parser.error("--duration must be between 1 and 30")

    settings.prepare_directories()

    free_space = shutil.disk_usage(settings.trace_dir).free

    if free_space < 3 * 1024**3:
        raise SystemExit("At least 3 GiB of free trace storage is required")

    print("===== WINTRACE CPU TRACE EXPERIMENT =====")

    print("Starting Windows Performance Recorder...")
    print("Recording baseline, workload and recovery.")
    print("Please wait for the recording to finish.")

    experiment = CpuTraceExperiment().run(
        workers=args.workers,
        workload_seconds=args.duration,
    )

    session = experiment.trace_session

    if session.trace_path is None:
        raise RuntimeError("Trace path unavailable")

    trace_path = Path(session.trace_path)

    print("\n[CPU EXPERIMENT RESULTS]")

    print(f"Workers: {experiment.worker_count}")
    print(f"Samples: {experiment.samples_collected}")

    print(f"Baseline CPU: {experiment.baseline_cpu_percent:.2f}%")

    print(f"Workload CPU: {experiment.workload_cpu_percent:.2f}%")

    print(f"Recovery CPU: {experiment.recovery_cpu_percent:.2f}%")

    print(f"Peak CPU: {experiment.peak_cpu_percent:.2f}%")

    print(f"Trace file: {trace_path}")

    print(f"ETL size: {trace_path.stat().st_size / 1024**2:.2f} MiB")

    print("\nConverting ETL to CSV...")

    csv_path = TraceConverter().convert_to_csv(trace_path)

    analysis = TraceAnalyzer().analyze(csv_path)

    print_analysis(analysis)

    report_path = export_trace_report(
        analysis,
        settings.report_dir / f"trace-{session.session_id}.json",
        experiment,
    )

    print(f"\nCSV trace: {csv_path}")
    print(f"JSON report: {report_path}")

    print("\n===== TRACE EXPERIMENT FINISHED =====")


if __name__ == "__main__":
    main()
