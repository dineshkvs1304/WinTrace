from wintrace.analytics.engine import AnalyticsEngine
from wintrace.analytics.scenarios import (
    make_baseline_and_observations,
)


def main() -> None:
    scenarios: list[tuple[str, list[float], int]] = [
        (
            "Normal observations",
            [19, 20, 21, 22, 18],
            0,
        ),
        (
            "Single high anomaly",
            [20, 21, 80, 19, 20],
            1,
        ),
        (
            "Single low anomaly",
            [20, 21, 2, 19, 20],
            1,
        ),
        (
            "Multiple anomalies",
            [80, 20, 75, 19, 90],
            3,
        ),
        (
            "Sustained workload shift",
            [60, 65, 70, 75, 80],
            5,
        ),
        (
            "Empty observations",
            [],
            0,
        ),
    ]

    engine = AnalyticsEngine()

    passed = 0

    print("===== STATISTICAL SCENARIO VALIDATION =====")

    for name, values, expected in scenarios:
        baseline, observations = make_baseline_and_observations(values)

        analysis = engine.analyze_metric(
            baseline,
            observations,
        )

        actual = len(analysis.anomalies)

        success = actual == expected

        passed += int(success)

        print(f"{name:30} | {'PASS' if success else 'FAIL'} | Expected={expected} Actual={actual}")

    print(f"\nPassed: {passed}/{len(scenarios)}")

    if passed != len(scenarios):
        raise SystemExit(1)

    print("\n===== ALL ANALYTICS SCENARIOS PASSED =====")


if __name__ == "__main__":
    main()
