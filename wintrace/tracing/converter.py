from pathlib import Path

from wintrace.tracing.commands import (
    TraceCommandError,
    run_trace_command,
)


class TraceConverter:
    """Converts native ETL files into structured CSV."""

    def convert_to_csv(
        self,
        trace_path: Path,
        output_path: Path | None = None,
    ) -> Path:
        trace_path = trace_path.resolve()

        if trace_path.suffix.casefold() != ".etl":
            raise ValueError("An ETL trace file is required")

        if not trace_path.is_file():
            raise FileNotFoundError(trace_path)

        if trace_path.stat().st_size == 0:
            raise ValueError("The ETL trace is empty")

        destination = (output_path or trace_path.with_suffix(".csv")).resolve()

        if destination.suffix.casefold() != ".csv":
            raise ValueError("CSV output path is required")

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if destination.exists():
            raise FileExistsError(destination)

        run_trace_command(
            [
                "tracerpt.exe",
                str(trace_path),
                "-o",
                str(destination),
                "-of",
                "CSV",
                "-y",
            ],
            timeout=300,
        )

        if not destination.is_file() or destination.stat().st_size == 0:
            raise TraceCommandError("Trace conversion produced no CSV output")

        return destination
