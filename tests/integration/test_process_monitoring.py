import os
import subprocess
import sys
import time

import pytest

from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.collectors.processes import ProcessCollector
from wintrace.diagnostics.process_ranking import rank_processes


@pytest.fixture(scope="module")
def snapshot() -> ProcessSnapshot:
    collector = ProcessCollector()

    collector.collect()
    time.sleep(1)

    return collector.collect()


def test_real_process_collection(
    snapshot: ProcessSnapshot,
) -> None:
    assert snapshot.discovered_processes > 0
    assert snapshot.collected_processes > 0

    assert (
        snapshot.collected_processes + snapshot.inaccessible_processes + snapshot.vanished_processes
        == snapshot.discovered_processes
    )


def test_current_python_process(
    snapshot: ProcessSnapshot,
) -> None:
    process = next(item for item in snapshot.processes if item.pid == os.getpid())

    assert process.memory_bytes is not None
    assert process.memory_bytes > 0

    assert process.thread_count is not None
    assert process.thread_count > 0


def test_real_cpu_percentages(
    snapshot: ProcessSnapshot,
) -> None:
    available = [item.cpu_percent for item in snapshot.processes if item.cpu_percent is not None]

    assert available

    assert all(0 <= value <= 100 for value in available)


def test_real_memory_ranking(
    snapshot: ProcessSnapshot,
) -> None:
    ranked = rank_processes(
        snapshot.processes,
        "memory",
        5,
    )

    assert 0 < len(ranked) <= 5

    values = [item.memory_bytes for item in ranked if item.memory_bytes is not None]

    assert values == sorted(values, reverse=True)


def test_real_process_json_roundtrip(
    snapshot: ProcessSnapshot,
) -> None:
    restored = ProcessSnapshot.model_validate_json(snapshot.model_dump_json())

    assert restored == snapshot


def test_real_process_lifecycle() -> None:
    collector = ProcessCollector()

    collector.collect()

    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import time; time.sleep(30)",
        ]
    )

    try:
        started = collector.collect()

        assert any(process.pid == child.pid for process in started.started_processes)

    finally:
        child.terminate()
        child.wait(timeout=10)

    exited = collector.collect()

    assert any(process.pid == child.pid for process in exited.exited_processes)
