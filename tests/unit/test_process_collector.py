from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import psutil

from wintrace.collectors.processes import (
    ProcessCollector,
    optional_read,
)


def fake_process(
    pid: int = 100,
    created: float = 1000.0,
    name: str = "worker.exe",
) -> MagicMock:
    process = MagicMock()

    process.pid = pid
    process.create_time.return_value = created
    process.name.return_value = name
    process.ppid.return_value = 1
    process.status.return_value = "running"

    process.cpu_times.return_value = SimpleNamespace(
        user=10.0,
        system=2.0,
    )

    process.memory_info.return_value = SimpleNamespace(
        rss=1024,
        vms=4096,
    )

    process.io_counters.return_value = SimpleNamespace(
        read_bytes=1000,
        write_bytes=2000,
    )

    process.num_threads.return_value = 4
    process.num_handles.return_value = 50

    return process


def test_initial_baseline() -> None:
    collector = ProcessCollector()

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        return_value=[fake_process()],
    ):
        snapshot = collector.collect()

    assert snapshot.baseline_established is False
    assert snapshot.collected_processes == 1
    assert snapshot.processes[0].cpu_percent is None
    assert snapshot.started_processes == []


def test_new_process_detection() -> None:
    collector = ProcessCollector()

    first = fake_process(100)
    second = fake_process(200)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        side_effect=[
            [first],
            [first, second],
        ],
    ):
        collector.collect()
        snapshot = collector.collect()

    assert snapshot.baseline_established
    assert [item.pid for item in snapshot.started_processes] == [200]


def test_exited_process_detection() -> None:
    collector = ProcessCollector()

    first = fake_process(100)
    second = fake_process(200)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        side_effect=[
            [first, second],
            [first],
        ],
    ):
        collector.collect()
        snapshot = collector.collect()

    assert [item.pid for item in snapshot.exited_processes] == [200]


def test_pid_reuse() -> None:
    collector = ProcessCollector()

    old = fake_process(100, 1000.0, "old.exe")
    new = fake_process(100, 2000.0, "new.exe")

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        side_effect=[[old], [new]],
    ):
        collector.collect()
        snapshot = collector.collect()

    assert len(snapshot.started_processes) == 1
    assert len(snapshot.exited_processes) == 1

    assert snapshot.started_processes[0].name == "new.exe"
    assert snapshot.exited_processes[0].name == "old.exe"

    assert snapshot.processes[0].cpu_percent is None


def test_access_denied() -> None:
    collector = ProcessCollector()

    process = fake_process()
    process.create_time.side_effect = psutil.AccessDenied(100)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        return_value=[process],
    ):
        snapshot = collector.collect()

    assert snapshot.inaccessible_processes == 1
    assert snapshot.collected_processes == 0


def test_process_disappears() -> None:
    collector = ProcessCollector()

    process = fake_process()
    process.name.side_effect = psutil.NoSuchProcess(100)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        return_value=[process],
    ):
        snapshot = collector.collect()

    assert snapshot.vanished_processes == 1
    assert snapshot.collected_processes == 0


def test_missing_optional_metrics() -> None:
    collector = ProcessCollector()

    process = fake_process()
    process.memory_info.side_effect = psutil.AccessDenied(100)
    process.io_counters.side_effect = psutil.AccessDenied(100)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        return_value=[process],
    ):
        snapshot = collector.collect()

    assert snapshot.collected_processes == 1
    assert snapshot.processes[0].memory_bytes is None
    assert snapshot.processes[0].read_bytes_per_second is None


def test_inaccessible_process_not_reported_as_exit() -> None:
    collector = ProcessCollector()

    accessible = fake_process(100)
    inaccessible = fake_process(100)

    inaccessible.create_time.side_effect = psutil.AccessDenied(100)

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        side_effect=[
            [accessible],
            [inaccessible],
            [accessible],
        ],
    ):
        collector.collect()

        second = collector.collect()
        third = collector.collect()

    assert second.exited_processes == []
    assert third.started_processes == []


def test_optional_read_success() -> None:
    assert optional_read(lambda: 42) == 42


def test_optional_read_access_denied() -> None:
    reader = MagicMock(side_effect=psutil.AccessDenied(100))

    assert optional_read(reader) is None


def test_process_counts() -> None:
    collector = ProcessCollector()

    with patch(
        "wintrace.collectors.processes.psutil.process_iter",
        return_value=[
            fake_process(100),
            fake_process(200),
            fake_process(300),
        ],
    ):
        snapshot = collector.collect()

    assert snapshot.discovered_processes == 3
    assert snapshot.collected_processes == 3
    assert snapshot.inaccessible_processes == 0
    assert snapshot.vanished_processes == 0
