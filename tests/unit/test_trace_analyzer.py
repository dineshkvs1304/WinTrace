from collections import Counter
from pathlib import Path

import pytest

from wintrace.tracing.analyzer import (
    TraceAnalyzer,
    detect_encoding,
    find_column,
    frequencies,
    normalize_header,
)


def create_trace(tmp_path: Path) -> Path:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Provider,EventType\nKernel,Sample\nKernel,Sample\nDisk,Read\nDisk,Write\n",
        encoding="utf-8",
    )

    return path


def test_normalize_header() -> None:
    assert normalize_header(" Event Name ") == "eventname"


def test_find_column() -> None:
    assert (
        find_column(
            ["Provider Name", "Event Type"],
            ("providername",),
        )
        == "Provider Name"
    )


def test_missing_column() -> None:
    assert (
        find_column(
            ["Unknown"],
            ("provider",),
        )
        is None
    )


def test_empty_frequencies() -> None:
    assert frequencies(Counter(), 0) == []


def test_frequency_percentage() -> None:
    result = frequencies(
        Counter({"CPU": 3, "Disk": 1}),
        4,
    )

    assert result[0].percentage == 75.0


def test_trace_analysis(tmp_path: Path) -> None:
    result = TraceAnalyzer().analyze(create_trace(tmp_path))

    assert result.total_events == 4
    assert result.unique_event_types == 3
    assert len(result.provider_counts) == 2


def test_provider_counts(tmp_path: Path) -> None:
    result = TraceAnalyzer().analyze(create_trace(tmp_path))

    assert sum(item.count for item in result.provider_counts) == 4


def test_event_counts(tmp_path: Path) -> None:
    result = TraceAnalyzer().analyze(create_trace(tmp_path))

    assert sum(item.count for item in result.event_type_counts) == 4


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        TraceAnalyzer().analyze(tmp_path / "missing.csv")


def test_empty_file(tmp_path: Path) -> None:
    path = tmp_path / "empty.csv"
    path.touch()

    with pytest.raises(ValueError):
        TraceAnalyzer().analyze(path)


def test_empty_event_rows(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Provider,EventType\n",
        encoding="utf-8",
    )

    result = TraceAnalyzer().analyze(path)

    assert result.total_events == 0
    assert result.warnings


def test_utf16_trace(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Provider,EventType\nKernel,Sample\n",
        encoding="utf-16",
    )

    assert detect_encoding(path) == "utf-16"

    assert TraceAnalyzer().analyze(path).total_events == 1


def test_tracerpt_headers(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Event Name,Type,Process ID,Thread ID\nPerfInfo,Sample,100,200\n",
        encoding="utf-8",
    )

    result = TraceAnalyzer().analyze(path)

    assert result.total_events == 1
    assert result.provider_counts[0].name == "PerfInfo"
    assert result.warnings


def test_unsupported_schema(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "ColumnA,ColumnB\nA,B\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        TraceAnalyzer().analyze(path)


def test_missing_event_type(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Provider\nKernel\n",
        encoding="utf-8",
    )

    result = TraceAnalyzer().analyze(path)

    assert result.total_events == 1
    assert result.warnings


def test_blank_rows(tmp_path: Path) -> None:
    path = tmp_path / "trace.csv"

    path.write_text(
        "Provider,EventType\nKernel,Sample\n,\n",
        encoding="utf-8",
    )

    assert TraceAnalyzer().analyze(path).total_events == 1
