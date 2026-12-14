import argparse
from pathlib import Path

from scripts.record_trace import print_analysis
from wintrace.config import settings
from wintrace.reports.trace_report import export_trace_report
from wintrace.tracing.analyzer import TraceAnalyzer
from wintrace.tracing.converter import TraceConverter


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze an existing Windows trace.")

    parser.add_argument(
        "trace",
        nargs="?",
        type=Path,
    )

    args = parser.parse_args()

    path = args.trace

    if path is None:
        traces = list(settings.trace_dir.glob("*.csv"))

        if not traces:
            raise SystemExit("No CSV traces found")

        path = max(
            traces,
            key=lambda item: item.stat().st_mtime,
        )

    if path.suffix.casefold() == ".etl":
        csv_path = path.with_suffix(".csv")

        if csv_path.exists():
            path = csv_path

        else:
            path = TraceConverter().convert_to_csv(path)

    if path.suffix.casefold() != ".csv":
        parser.error("Provide an ETL or CSV trace")

    analysis = TraceAnalyzer().analyze(path)

    print_analysis(analysis)

    report = export_trace_report(
        analysis,
        settings.report_dir / f"analysis-{path.stem}.json",
    )

    print(f"\nAnalysis report: {report}")


if __name__ == "__main__":
    main()
