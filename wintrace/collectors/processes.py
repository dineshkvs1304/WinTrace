import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime

import psutil

from wintrace.collectors.process_models import (
    ProcessIdentity,
    ProcessMetrics,
    ProcessSnapshot,
)
from wintrace.collectors.process_rates import (
    ProcessCounters,
    calculate_cpu_percent,
    calculate_io_rate,
)

logger = logging.getLogger(__name__)

ProcessKey = tuple[int, float]


def optional_read[T](reader: Callable[[], T]) -> T | None:
    try:
        return reader()

    except (
        psutil.AccessDenied,
        psutil.ZombieProcess,
        NotImplementedError,
        OSError,
    ):
        return None


class ProcessCollector:
    """Samples running processes without modifying their state."""

    def __init__(self) -> None:
        self._previous: dict[ProcessKey, ProcessCounters] = {}

        self._identities: dict[ProcessKey, ProcessIdentity] = {}

        self._baseline_ready = False

        self._logical_cores = psutil.cpu_count(logical=True) or 1

    def _read_process(
        self,
        process: psutil.Process,
        total_memory: int,
    ) -> tuple[
        ProcessKey,
        ProcessMetrics,
        ProcessCounters,
    ]:
        with process.oneshot():
            pid = process.pid
            created = process.create_time()
            name = process.name()

            key = (pid, created)

            parent_pid = optional_read(process.ppid)
            status = optional_read(process.status)

            cpu_times = optional_read(process.cpu_times)
            memory = optional_read(process.memory_info)
            io = optional_read(process.io_counters)

            threads = optional_read(process.num_threads)

            handles: int | None = None

            if hasattr(process, "num_handles"):
                handles = optional_read(process.num_handles)

        current = ProcessCounters(
            timestamp=time.monotonic(),
            cpu_seconds=(cpu_times.user + cpu_times.system if cpu_times is not None else None),
            read_bytes=(io.read_bytes if io is not None else None),
            write_bytes=(io.write_bytes if io is not None else None),
        )

        previous = self._previous.get(key)

        cpu_percent: float | None = None
        read_rate: float | None = None
        write_rate: float | None = None

        if previous is not None:
            elapsed = current.timestamp - previous.timestamp

            cpu_percent = calculate_cpu_percent(
                current.cpu_seconds,
                previous.cpu_seconds,
                elapsed,
                self._logical_cores,
            )

            read_rate = calculate_io_rate(
                current.read_bytes,
                previous.read_bytes,
                elapsed,
            )

            write_rate = calculate_io_rate(
                current.write_bytes,
                previous.write_bytes,
                elapsed,
            )

        memory_percent: float | None = None

        if memory is not None and total_memory > 0:
            memory_percent = min(
                100.0,
                memory.rss / total_memory * 100,
            )

        metrics = ProcessMetrics(
            pid=pid,
            name=name,
            create_time=created,
            parent_pid=parent_pid,
            cpu_percent=cpu_percent,
            memory_bytes=(memory.rss if memory is not None else None),
            virtual_memory_bytes=(memory.vms if memory is not None else None),
            memory_percent=memory_percent,
            thread_count=threads,
            handle_count=handles,
            read_bytes_per_second=read_rate,
            write_bytes_per_second=write_rate,
            status=status,
        )

        return key, metrics, current

    def collect(self) -> ProcessSnapshot:
        started = time.monotonic()
        timestamp = datetime.now(UTC)

        total_memory = psutil.virtual_memory().total

        # Clear cached Process objects so PID reuse is handled
        # using a fresh creation-time lookup.
        psutil.process_iter.cache_clear()

        current_counters: dict[ProcessKey, ProcessCounters] = {}

        current_identities: dict[ProcessKey, ProcessIdentity] = {}

        processes: list[ProcessMetrics] = []

        discovered = 0
        inaccessible = 0
        vanished = 0

        observed_pids: set[int] = set()
        warnings: list[str] = []

        for process in psutil.process_iter():
            discovered += 1
            observed_pids.add(process.pid)

            try:
                key, metrics, counters = self._read_process(
                    process,
                    total_memory,
                )

            except psutil.AccessDenied:
                inaccessible += 1
                continue

            except (
                psutil.NoSuchProcess,
                psutil.ZombieProcess,
            ):
                vanished += 1
                continue

            except OSError as error:
                inaccessible += 1

                logger.debug(
                    "Unable to inspect PID %s: %s",
                    process.pid,
                    error,
                )

                continue

            current_counters[key] = counters

            current_identities[key] = ProcessIdentity(
                pid=metrics.pid,
                name=metrics.name,
                create_time=metrics.create_time,
            )

            processes.append(metrics)

        started_processes: list[ProcessIdentity] = []
        exited_processes: list[ProcessIdentity] = []

        current_keys = set(current_identities)
        previous_keys = set(self._identities)

        collected_pids = {identity.pid for identity in current_identities.values()}

        if self._baseline_ready:
            started_processes = [current_identities[key] for key in current_keys - previous_keys]

            for key in previous_keys - current_keys:
                identity = self._identities[key]

                if identity.pid not in observed_pids or identity.pid in collected_pids:
                    exited_processes.append(identity)

                else:
                    # An observed but inaccessible PID is not
                    # sufficient evidence of process termination.
                    current_identities[key] = identity

        if inaccessible:
            warnings.append(f"{inaccessible} processes could not be inspected")

        if vanished:
            warnings.append(f"{vanished} processes disappeared during sampling")

        self._previous = current_counters
        self._identities = current_identities

        baseline_established = self._baseline_ready
        self._baseline_ready = True

        processes.sort(key=lambda process: process.pid)

        started_processes.sort(key=lambda process: process.pid)
        exited_processes.sort(key=lambda process: process.pid)

        duration = (time.monotonic() - started) * 1000

        return ProcessSnapshot(
            timestamp=timestamp,
            collection_duration_ms=duration,
            discovered_processes=discovered,
            collected_processes=len(processes),
            inaccessible_processes=inaccessible,
            vanished_processes=vanished,
            baseline_established=baseline_established,
            processes=processes,
            started_processes=started_processes,
            exited_processes=exited_processes,
            warnings=warnings,
        )
