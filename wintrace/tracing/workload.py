import multiprocessing
import time
from multiprocessing.process import BaseProcess


def cpu_worker(duration: float) -> None:
    deadline = time.monotonic() + duration

    value = 1

    while time.monotonic() < deadline:
        for number in range(1, 10000):
            value = (value * number + number) % 1000000007


class CpuWorkload:
    """Runs a bounded CPU workload in separate processes."""

    def __init__(
        self,
        workers: int = 2,
        duration: float = 10.0,
    ) -> None:
        if not 1 <= workers <= 4:
            raise ValueError("Worker count must be between 1 and 4")

        if not 1 <= duration <= 30:
            raise ValueError("Duration must be between 1 and 30 seconds")

        self.workers = workers
        self.duration = duration

        self.processes: list[BaseProcess] = []

    def start(self) -> None:
        if self.processes:
            raise RuntimeError("Workload already started")

        context = multiprocessing.get_context("spawn")

        try:
            for _ in range(self.workers):
                process = context.Process(
                    target=cpu_worker,
                    args=(self.duration,),
                    daemon=True,
                )

                process.start()
                self.processes.append(process)

        except BaseException:
            self.stop()
            raise

    def stop(self) -> None:
        for process in self.processes:
            process.join(timeout=0.5)

            if process.is_alive():
                process.terminate()
                process.join(timeout=3)

            if process.is_alive():
                process.kill()
                process.join()

            process.close()

        self.processes.clear()
