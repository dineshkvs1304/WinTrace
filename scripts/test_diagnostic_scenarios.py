from wintrace.collectors.models import TelemetrySnapshot
from wintrace.diagnostics.engine import DiagnosticEngine
from wintrace.diagnostics.scenarios import make_scenario


def main() -> None:
    scenarios: list[tuple[str, list[TelemetrySnapshot], set[str]]] = [
        (
            "Normal operation",
            make_scenario(),
            set(),
        ),
        (
            "CPU warning",
            make_scenario(cpu=90),
            {"CPU_SATURATION"},
        ),
        (
            "Critical CPU",
            make_scenario(cpu=98),
            {"CPU_SATURATION"},
        ),
        (
            "Memory pressure",
            make_scenario(memory=96),
            {"MEMORY_PRESSURE"},
        ),
        (
            "Storage capacity pressure",
            make_scenario(disk=98),
            {"STORAGE_CAPACITY_PRESSURE"},
        ),
        (
            "Elevated disk activity",
            make_scenario(disk_io_mib=100),
            {"ELEVATED_DISK_ACTIVITY"},
        ),
        (
            "Multiple simultaneous conditions",
            make_scenario(
                cpu=98,
                memory=96,
                disk=98,
                disk_io_mib=100,
            ),
            {
                "CPU_SATURATION",
                "MEMORY_PRESSURE",
                "STORAGE_CAPACITY_PRESSURE",
                "ELEVATED_DISK_ACTIVITY",
            },
        ),
        (
            "Insufficient samples",
            make_scenario(cpu=99, samples=2),
            set(),
        ),
    ]

    engine = DiagnosticEngine()

    passed = 0

    print("===== SYNTHETIC DIAGNOSTIC VALIDATION =====")

    for name, samples, expected in scenarios:
        report = engine.analyze(samples)

        actual = {finding.code for finding in report.findings}

        success = actual == expected

        print(f"{name:35} | {'PASS' if success else 'FAIL'} | {report.overall_severity}")

        if not success:
            print(f"  Expected: {sorted(expected)}")
            print(f"  Actual: {sorted(actual)}")

        passed += int(success)

    print(f"\nPassed: {passed}/{len(scenarios)}")

    if passed != len(scenarios):
        raise SystemExit(1)

    print("\n===== ALL SCENARIOS PASSED =====")


if __name__ == "__main__":
    main()
