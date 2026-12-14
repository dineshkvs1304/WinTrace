from pathlib import Path
from unittest.mock import patch

import pytest

from wintrace.tracing.commands import TraceCommandError
from wintrace.tracing.recorder import TraceRecorder


def test_start_recording(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch(
        "wintrace.tracing.recorder.run_trace_command",
        return_value="",
    ):
        session = recorder.start()

    assert session.state == "recording"
    assert session.profile == "CPU"
    assert session.started_at is not None


def test_invalid_profile(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        TraceRecorder(tmp_path).start("invalid")


def test_duplicate_recording(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch("wintrace.tracing.recorder.run_trace_command"):
        recorder.start()

        with pytest.raises(RuntimeError):
            recorder.start()


def test_start_failure(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch(
        "wintrace.tracing.recorder.run_trace_command",
        side_effect=TraceCommandError("Access denied"),
    ):
        with pytest.raises(TraceCommandError):
            recorder.start()

    assert recorder.session is not None
    assert recorder.session.state == "failed"


def test_stop_recording(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch("wintrace.tracing.recorder.run_trace_command"):
        session = recorder.start()

        assert session.trace_path is not None

        Path(session.trace_path).write_bytes(b"synthetic trace")

        result = recorder.stop()

    assert result.state == "completed"
    assert result.trace_size_bytes == 15
    assert result.duration_seconds is not None


def test_stop_without_recording(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError):
        TraceRecorder(tmp_path).stop()


def test_missing_trace_output(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch("wintrace.tracing.recorder.run_trace_command"):
        recorder.start()

        with pytest.raises(TraceCommandError):
            recorder.stop()


def test_cancel_recording(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch("wintrace.tracing.recorder.run_trace_command") as command:
        session = recorder.start()
        recorder.cancel()

    assert session.state == "cancelled"

    command.assert_called_with(
        ["wpr.exe", "-cancel"],
        timeout=60,
    )


def test_cancel_unowned_recording(tmp_path: Path) -> None:
    recorder = TraceRecorder(tmp_path)

    with patch("wintrace.tracing.recorder.run_trace_command") as command:
        recorder.cancel()

    command.assert_not_called()


def test_status(tmp_path: Path) -> None:
    with patch(
        "wintrace.tracing.recorder.run_trace_command",
        return_value="Not recording",
    ):
        assert TraceRecorder(tmp_path).status() == "Not recording"
