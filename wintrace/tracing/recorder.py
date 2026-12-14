import logging
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from wintrace.config import settings
from wintrace.tracing.commands import (
    TraceCommandError,
    run_trace_command,
)
from wintrace.tracing.models import TraceSession

logger = logging.getLogger(__name__)

SUPPORTED_PROFILES = frozenset(
    {
        "CPU",
        "GeneralProfile",
        "DiskIO",
        "FileIO",
    }
)


class TraceRecorder:
    """Manages a WPR recording started by this instance."""

    def __init__(
        self,
        output_directory: Path | None = None,
    ) -> None:
        self.output_directory = output_directory or settings.trace_dir

        self.session: TraceSession | None = None
        self._owns_recording = False
        self._started_monotonic: float | None = None

    def status(self) -> str:
        return run_trace_command(
            ["wpr.exe", "-status"],
            timeout=15,
        )

    def start(
        self,
        profile: str = "CPU",
    ) -> TraceSession:
        if profile not in SUPPORTED_PROFILES:
            raise ValueError(f"Unsupported WPR profile: {profile}")

        if self._owns_recording:
            raise RuntimeError("A recording is already active")

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        session_id = uuid4().hex

        trace_path = (self.output_directory / f"{profile.lower()}-{session_id}.etl").resolve()

        self.session = TraceSession(
            session_id=session_id,
            profile=profile,
            trace_path=str(trace_path),
        )

        try:
            run_trace_command(
                ["wpr.exe", "-start", profile],
                timeout=60,
            )

        except TraceCommandError as error:
            self.session.state = "failed"
            self.session.error = str(error)
            raise

        self._owns_recording = True
        self._started_monotonic = time.monotonic()

        self.session.started_at = datetime.now(UTC)
        self.session.state = "recording"

        logger.info(
            "Started WPR recording: %s",
            session_id,
        )

        return self.session

    def stop(self) -> TraceSession:
        if not self._owns_recording or self.session is None:
            raise RuntimeError("No owned recording is active")

        session = self.session

        if session.trace_path is None:
            raise RuntimeError("Trace output path is missing")

        finished = datetime.now(UTC)

        elapsed = (
            time.monotonic() - self._started_monotonic
            if self._started_monotonic is not None
            else 0.0
        )

        try:
            run_trace_command(
                [
                    "wpr.exe",
                    "-stop",
                    session.trace_path,
                ],
                timeout=180,
            )

        except TraceCommandError as error:
            session.error = str(error)
            raise

        self._owns_recording = False

        session.finished_at = finished
        session.duration_seconds = elapsed

        path = Path(session.trace_path)

        if not path.is_file() or path.stat().st_size == 0:
            session.state = "failed"
            session.error = "Trace file is missing or empty"

            raise TraceCommandError(session.error)

        session.trace_size_bytes = path.stat().st_size
        session.state = "completed"
        session.error = None

        logger.info(
            "Completed WPR recording: %s",
            session.session_id,
        )

        return session

    def cancel(self) -> None:
        if not self._owns_recording:
            return

        run_trace_command(
            ["wpr.exe", "-cancel"],
            timeout=60,
        )

        self._owns_recording = False

        if self.session is not None:
            self.session.state = "cancelled"
            self.session.finished_at = datetime.now(UTC)
