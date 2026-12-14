import pytest

from wintrace.collectors.process_models import ProcessMetrics
from wintrace.diagnostics.process_ranking import rank_processes


@pytest.fixture
def processes() -> list[ProcessMetrics]:
    return [
        ProcessMetrics(
            pid=101,
            name="editor.exe",
            create_time=1000,
            cpu_percent=20,
            memory_bytes=1000,
            thread_count=10,
            handle_count=100,
            read_bytes_per_second=100,
            write_bytes_per_second=50,
        ),
        ProcessMetrics(
            pid=102,
            name="browser.exe",
            create_time=1001,
            cpu_percent=40,
            memory_bytes=3000,
            thread_count=20,
            handle_count=300,
            read_bytes_per_second=50,
            write_bytes_per_second=25,
        ),
        ProcessMetrics(
            pid=103,
            name="worker.exe",
            create_time=1002,
            cpu_percent=10,
            memory_bytes=2000,
            thread_count=30,
            handle_count=200,
            read_bytes_per_second=300,
            write_bytes_per_second=200,
        ),
    ]


def test_cpu_ranking(processes: list[ProcessMetrics]) -> None:
    result = rank_processes(processes, "cpu")

    assert [item.pid for item in result] == [102, 101, 103]


def test_memory_ranking(processes: list[ProcessMetrics]) -> None:
    result = rank_processes(processes, "memory")

    assert [item.pid for item in result] == [102, 103, 101]


def test_io_ranking(processes: list[ProcessMetrics]) -> None:
    result = rank_processes(processes, "io")

    assert [item.pid for item in result] == [103, 101, 102]


def test_thread_ranking(processes: list[ProcessMetrics]) -> None:
    result = rank_processes(processes, "threads")

    assert [item.pid for item in result] == [103, 102, 101]


def test_handle_ranking(processes: list[ProcessMetrics]) -> None:
    result = rank_processes(processes, "handles")

    assert [item.pid for item in result] == [102, 103, 101]


def test_ranking_limit(processes: list[ProcessMetrics]) -> None:
    assert len(rank_processes(processes, "cpu", 2)) == 2


def test_missing_metrics(processes: list[ProcessMetrics]) -> None:
    processes[0].cpu_percent = None

    result = rank_processes(processes, "cpu")

    assert [item.pid for item in result] == [102, 103]


def test_empty_process_list() -> None:
    assert rank_processes([], "cpu") == []


def test_invalid_limit(processes: list[ProcessMetrics]) -> None:
    with pytest.raises(ValueError, match="positive"):
        rank_processes(processes, "cpu", 0)


def test_deterministic_tie_order(
    processes: list[ProcessMetrics],
) -> None:
    for process in processes:
        process.cpu_percent = 10

    result = rank_processes(
        list(reversed(processes)),
        "cpu",
    )

    assert [item.pid for item in result] == [101, 102, 103]
