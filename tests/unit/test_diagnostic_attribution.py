from wintrace.collectors.process_models import (
    ProcessMetrics,
    ProcessSnapshot,
)
from wintrace.diagnostics.attribution import attribute_processes
from wintrace.diagnostics.config import DiagnosticConfig
from wintrace.diagnostics.resource_rules import detect_cpu_pressure
from wintrace.diagnostics.scenarios import make_scenario


def test_process_attribution() -> None:
    samples = make_scenario(cpu=95)

    finding = detect_cpu_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    snapshot = ProcessSnapshot(
        timestamp=samples[3].timestamp,
        collection_duration_ms=5,
        discovered_processes=3,
        collected_processes=3,
        inaccessible_processes=0,
        vanished_processes=0,
        baseline_established=True,
        processes=[
            ProcessMetrics(
                pid=100,
                name="worker.exe",
                create_time=100,
                cpu_percent=35,
            ),
            ProcessMetrics(
                pid=200,
                name="browser.exe",
                create_time=200,
                cpu_percent=20,
            ),
            ProcessMetrics(
                pid=300,
                name="idle.exe",
                create_time=300,
                cpu_percent=1,
            ),
        ],
    )

    related = attribute_processes(
        finding,
        [snapshot],
        DiagnosticConfig(),
    )

    assert len(related) == 2
    assert related[0].pid == 100
    assert related[1].pid == 200


def test_empty_process_snapshots() -> None:
    finding = detect_cpu_pressure(
        make_scenario(cpu=99),
        DiagnosticConfig(),
    )[0]

    assert not attribute_processes(
        finding,
        [],
        DiagnosticConfig(),
    )


def test_process_identity_and_peak() -> None:
    samples = make_scenario(cpu=99)

    finding = detect_cpu_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    snapshots = []

    for index, value in enumerate([15, 25, 40]):
        snapshots.append(
            ProcessSnapshot(
                timestamp=samples[index].timestamp,
                collection_duration_ms=1,
                discovered_processes=1,
                collected_processes=1,
                inaccessible_processes=0,
                vanished_processes=0,
                baseline_established=True,
                processes=[
                    ProcessMetrics(
                        pid=100,
                        name="worker.exe",
                        create_time=100,
                        cpu_percent=value,
                    )
                ],
            )
        )

    related = attribute_processes(
        finding,
        snapshots,
        DiagnosticConfig(),
    )

    assert len(related) == 1
    assert related[0].observed_value == 40


def test_pid_reuse() -> None:
    samples = make_scenario(cpu=99)

    finding = detect_cpu_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    snapshot = ProcessSnapshot(
        timestamp=samples[2].timestamp,
        collection_duration_ms=1,
        discovered_processes=2,
        collected_processes=2,
        inaccessible_processes=0,
        vanished_processes=0,
        baseline_established=True,
        processes=[
            ProcessMetrics(
                pid=100,
                name="first.exe",
                create_time=100,
                cpu_percent=30,
            ),
            ProcessMetrics(
                pid=100,
                name="second.exe",
                create_time=200,
                cpu_percent=40,
            ),
        ],
    )

    related = attribute_processes(
        finding,
        [snapshot],
        DiagnosticConfig(),
    )

    assert len(related) == 2


def test_process_limit() -> None:
    samples = make_scenario(cpu=99)

    finding = detect_cpu_pressure(
        samples,
        DiagnosticConfig(),
    )[0]

    snapshot = ProcessSnapshot(
        timestamp=samples[2].timestamp,
        collection_duration_ms=1,
        discovered_processes=10,
        collected_processes=10,
        inaccessible_processes=0,
        vanished_processes=0,
        baseline_established=True,
        processes=[
            ProcessMetrics(
                pid=index,
                name=f"worker-{index}",
                create_time=100,
                cpu_percent=20,
            )
            for index in range(10)
        ],
    )

    related = attribute_processes(
        finding,
        [snapshot],
        DiagnosticConfig(maximum_related_processes=3),
    )

    assert len(related) == 3
