import logging
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime

from wintrace.service.backoff import retry_delay
from wintrace.service.models import WorkerHealth

logger = logging.getLogger(__name__)


class PeriodicWorker:
    def __init__(
        self,
        name: str,
        task: Callable[[], int],
        interval: float,
        retry_base: float = 2.0,
        retry_max: float = 120.0,
    ) -> None:
        if interval <= 0:
            raise ValueError("Worker interval must be positive")

        retry_delay(
            1,
            retry_base,
            retry_max,
        )

        self.name = name
        self.task = task
        self.interval = interval

        self.retry_base = retry_base
        self.retry_max = retry_max

        self._stop_event = threading.Event()

        self._lock = threading.Lock()

        self._thread: threading.Thread | None = None

        self._health = WorkerHealth(
            name=name,
            interval_seconds=interval,
        )

    def start(self) -> None:
        with self._lock:
            if self._thread is not None:
                raise RuntimeError(f"Worker {self.name} has already been started")

            self._thread = threading.Thread(
                target=self._run,
                name=f"wintrace-{self.name}",
                daemon=False,
            )

            self._thread.start()

    def request_stop(self) -> None:
        self._stop_event.set()

    def join(
        self,
        timeout: float | None = None,
    ) -> bool:
        thread = self._thread

        if thread is None:
            return True

        thread.join(timeout)

        return not thread.is_alive()

    def is_alive(self) -> bool:
        thread = self._thread

        return thread is not None and thread.is_alive()

    def health(self) -> WorkerHealth:
        with self._lock:
            return self._health.model_copy(deep=True)

    def _execute(self) -> float:
        started = time.perf_counter()

        with self._lock:
            self._health.state = "running"

            self._health.total_runs += 1

            self._health.last_started_at = datetime.now(UTC)

            self._health.next_delay_seconds = None

        try:
            written = self.task()

            if written < 0:
                raise ValueError("Task returned negative record count")

        except Exception as error:
            with self._lock:
                self._health.failed_runs += 1

                self._health.consecutive_failures += 1

                self._health.last_error = f"{type(error).__name__}: {error}"

                self._health.state = "backoff"

                delay = retry_delay(
                    self._health.consecutive_failures,
                    self.retry_base,
                    self.retry_max,
                )

            logger.exception(
                "Worker %s failed; retrying in %.2f seconds",
                self.name,
                delay,
            )

        else:
            with self._lock:
                self._health.successful_runs += 1

                self._health.consecutive_failures = 0

                self._health.records_written += written

                self._health.last_success_at = datetime.now(UTC)

                self._health.last_error = None

                self._health.state = "waiting"

            delay = self.interval

        finally:
            elapsed = time.perf_counter() - started

            with self._lock:
                self._health.last_finished_at = datetime.now(UTC)

                self._health.last_duration_ms = elapsed * 1000

        with self._lock:
            self._health.next_delay_seconds = delay

        return delay

    def _run(self) -> None:
        logger.info(
            "Worker %s started",
            self.name,
        )

        try:
            while not self._stop_event.is_set():
                delay = self._execute()

                if self._stop_event.wait(delay):
                    break

        finally:
            with self._lock:
                self._health.state = "stopped"

                self._health.next_delay_seconds = None

            logger.info(
                "Worker %s stopped",
                self.name,
            )
