from pathlib import Path
from unittest.mock import patch

import pytest

from wintrace.tracing.commands import TraceCommandError
from wintrace.tracing.converter import TraceConverter


def test_invalid_extension(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        TraceConverter().convert_to_csv(tmp_path / "trace.txt")


def test_missing_trace(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        TraceConverter().convert_to_csv(tmp_path / "trace.etl")


def test_empty_trace(tmp_path: Path) -> None:
    trace = tmp_path / "trace.etl"
    trace.touch()

    with pytest.raises(ValueError):
        TraceConverter().convert_to_csv(trace)


def test_invalid_output_extension(tmp_path: Path) -> None:
    trace = tmp_path / "trace.etl"
    trace.write_bytes(b"test")

    with pytest.raises(ValueError):
        TraceConverter().convert_to_csv(
            trace,
            tmp_path / "output.txt",
        )


def test_existing_output(tmp_path: Path) -> None:
    trace = tmp_path / "trace.etl"
    trace.write_bytes(b"test")

    trace.with_suffix(".csv").touch()

    with pytest.raises(FileExistsError):
        TraceConverter().convert_to_csv(trace)


def test_successful_conversion(tmp_path: Path) -> None:
    trace = tmp_path / "trace.etl"
    trace.write_bytes(b"test")

    destination = trace.with_suffix(".csv")

    def fake_conversion(
        *args: object,
        **kwargs: object,
    ) -> str:
        destination.write_text(
            "Provider,EventType\nKernel,CPU\n",
            encoding="utf-8",
        )

        return "Success"

    with patch(
        "wintrace.tracing.converter.run_trace_command",
        side_effect=fake_conversion,
    ):
        result = TraceConverter().convert_to_csv(trace)

    assert result == destination
    assert result.stat().st_size > 0


def test_missing_conversion_output(tmp_path: Path) -> None:
    trace = tmp_path / "trace.etl"
    trace.write_bytes(b"test")

    with patch("wintrace.tracing.converter.run_trace_command"):
        with pytest.raises(TraceCommandError):
            TraceConverter().convert_to_csv(trace)
