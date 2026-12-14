from types import SimpleNamespace
from unittest.mock import patch

import pytest

from wintrace.collectors.system import SystemCollector


def disk_counters(
    read_bytes: int,
    write_bytes: int,
    read_count: int,
    write_count: int,
) -> SimpleNamespace:
    return SimpleNamespace(
        read_bytes=read_bytes,
        write_bytes=write_bytes,
        read_count=read_count,
        write_count=write_count,
    )


def network_counters(
    sent: int,
    received: int,
    packets_sent: int,
    packets_received: int,
) -> SimpleNamespace:
    return SimpleNamespace(
        bytes_sent=sent,
        bytes_recv=received,
        packets_sent=packets_sent,
        packets_recv=packets_received,
        errin=0,
        errout=0,
        dropin=0,
        dropout=0,
    )


def test_first_disk_sample_has_no_rate() -> None:
    collector = SystemCollector()

    with patch(
        "wintrace.collectors.system.psutil.disk_io_counters",
        return_value=disk_counters(1000, 2000, 10, 20),
    ):
        assert collector.collect_disk_io([]) is None


def test_disk_throughput() -> None:
    collector = SystemCollector()

    with (
        patch(
            "wintrace.collectors.system.psutil.disk_io_counters",
            side_effect=[
                disk_counters(1000, 2000, 10, 20),
                disk_counters(3000, 6000, 30, 60),
            ],
        ),
        patch(
            "wintrace.collectors.system.time.monotonic",
            side_effect=[10.0, 12.0],
        ),
    ):
        collector.collect_disk_io([])
        metrics = collector.collect_disk_io([])

    assert metrics is not None
    assert metrics.read_bytes_per_second == 1000.0
    assert metrics.write_bytes_per_second == 2000.0
    assert metrics.reads_per_second == 10.0
    assert metrics.writes_per_second == 20.0


def test_disk_counter_reset() -> None:
    collector = SystemCollector()
    warnings: list[str] = []

    with (
        patch(
            "wintrace.collectors.system.psutil.disk_io_counters",
            side_effect=[
                disk_counters(5000, 6000, 50, 60),
                disk_counters(100, 200, 1, 2),
            ],
        ),
        patch(
            "wintrace.collectors.system.time.monotonic",
            side_effect=[10.0, 12.0],
        ),
    ):
        collector.collect_disk_io(warnings)

        assert collector.collect_disk_io(warnings) is None

    assert any("reset" in warning for warning in warnings)


def test_unavailable_disk_counters() -> None:
    collector = SystemCollector()
    warnings: list[str] = []

    with patch(
        "wintrace.collectors.system.psutil.disk_io_counters",
        return_value=None,
    ):
        assert collector.collect_disk_io(warnings) is None

    assert "Disk I/O counters unavailable" in warnings


def test_first_network_sample_has_no_rate() -> None:
    collector = SystemCollector()

    with patch(
        "wintrace.collectors.system.psutil.net_io_counters",
        return_value=network_counters(1000, 2000, 10, 20),
    ):
        assert collector.collect_network([]) is None


def test_network_throughput() -> None:
    collector = SystemCollector()

    with (
        patch(
            "wintrace.collectors.system.psutil.net_io_counters",
            side_effect=[
                network_counters(1000, 2000, 10, 20),
                network_counters(3000, 8000, 30, 80),
            ],
        ),
        patch(
            "wintrace.collectors.system.time.monotonic",
            side_effect=[10.0, 12.0],
        ),
    ):
        collector.collect_network([])
        metrics = collector.collect_network([])

    assert metrics is not None
    assert metrics.sent_bytes_per_second == 1000.0
    assert metrics.received_bytes_per_second == 3000.0
    assert metrics.sent_packets_per_second == 10.0
    assert metrics.received_packets_per_second == 30.0


def test_network_counter_reset() -> None:
    collector = SystemCollector()
    warnings: list[str] = []

    with (
        patch(
            "wintrace.collectors.system.psutil.net_io_counters",
            side_effect=[
                network_counters(5000, 6000, 50, 60),
                network_counters(100, 200, 1, 2),
            ],
        ),
        patch(
            "wintrace.collectors.system.time.monotonic",
            side_effect=[10.0, 12.0],
        ),
    ):
        collector.collect_network(warnings)

        assert collector.collect_network(warnings) is None

    assert any("reset" in warning for warning in warnings)


def test_unavailable_network_counters() -> None:
    collector = SystemCollector()
    warnings: list[str] = []

    with patch(
        "wintrace.collectors.system.psutil.net_io_counters",
        return_value=None,
    ):
        assert collector.collect_network(warnings) is None

    assert "Network counters unavailable" in warnings


def test_unavailable_cpu_frequency() -> None:
    collector = SystemCollector()

    with patch(
        "wintrace.collectors.system.psutil.cpu_freq",
        return_value=None,
    ):
        metrics = collector.collect_cpu()

    assert metrics.current_frequency_mhz is None
    assert metrics.min_frequency_mhz is None
    assert metrics.max_frequency_mhz is None


def test_inaccessible_disk_partition() -> None:
    collector = SystemCollector()
    warnings: list[str] = []

    partition = SimpleNamespace(
        device="X:",
        mountpoint="X:\\",
        fstype="NTFS",
    )

    with (
        patch(
            "wintrace.collectors.system.psutil.disk_partitions",
            return_value=[partition],
        ),
        patch(
            "wintrace.collectors.system.psutil.disk_usage",
            side_effect=PermissionError("Access denied"),
        ),
    ):
        assert collector.collect_disks(warnings) == []

    assert len(warnings) == 1
    assert "Access denied" in warnings[0]


@pytest.mark.parametrize("elapsed", [0.0, -1.0])
def test_invalid_disk_sampling_interval(elapsed: float) -> None:
    collector = SystemCollector()

    with (
        patch(
            "wintrace.collectors.system.psutil.disk_io_counters",
            side_effect=[
                disk_counters(1000, 2000, 10, 20),
                disk_counters(2000, 4000, 20, 40),
            ],
        ),
        patch(
            "wintrace.collectors.system.time.monotonic",
            side_effect=[10.0, 10.0 + elapsed],
        ),
    ):
        collector.collect_disk_io([])

        assert collector.collect_disk_io([]) is None
