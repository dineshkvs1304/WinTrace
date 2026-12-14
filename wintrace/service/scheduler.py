import threading
import time
from collections.abc import Callable

from wintrace.service.models import WorkerHealth
from wintrace.service.worker import PeriodicWorker


class Scheduler:
    def __init__(
        self,
        retry_base: float = 2.0,
        retry_max: float = 120.0,
    ) -> None:
        self.retry_base = retry_base
        self.retry_max = retry_max

        self._workers: dict[str, PeriodicWorker] = {}

        self._lock = threading.Lock()

        self._started = False
        self._closed = False

    def register(
        self,
        name: str,
        task: Callable[[], int],
        interval: float,
    ) -> None:
        with self._lock:
            if self._started or self._closed:
                raise RuntimeError("Cannot register workers after startup or shutdown")

            if name in self._workers:
                raise ValueError(f"Duplicate worker: {name}")

            self._workers[name] = PeriodicWorker(
                name=name,
                task=task,
                interval=interval,
                retry_base=self.retry_base,
                retry_max=self.retry_max,
            )

    def start(self) -> None:
        with self._lock:
            if self._started or self._closed:
                raise RuntimeError("Scheduler cannot be started again")

            self._started = True

            started_workers: list[PeriodicWorker] = []

            try:
                for worker in self._workers.values():
                    worker.start()

                    started_workers.append(worker)

            except BaseException:
                self._closed = True

                for worker in started_workers:
                    worker.request_stop()

                for worker in started_workers:
                    worker.join()

                raise

    def stop(
        self,
        timeout: float = 120.0,
    ) -> list[str]:
        if timeout < 0:
            raise ValueError("Shutdown timeout cannot be negative")

        with self._lock:
            self._closed = True

            workers = list(self._workers.values())

        for worker in workers:
            worker.request_stop()

        deadline = time.monotonic() + timeout

        unfinished: list[str] = []

        for worker in workers:
            remaining = max(
                0.0,
                deadline - time.monotonic(),
            )

            if not worker.join(remaining):
                unfinished.append(worker.name)

        return unfinished

    def health(self) -> list[WorkerHealth]:
        with self._lock:
            workers = list(self._workers.values())

        return [worker.health() for worker in workers]

    def active_count(self) -> int:
        with self._lock:
            workers = list(self._workers.values())

        return sum(worker.is_alive() for worker in workers)
