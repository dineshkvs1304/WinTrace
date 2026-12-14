from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

from wintrace.collectors.hardware_models import PowerSnapshot
from wintrace.collectors.models import TelemetrySnapshot
from wintrace.collectors.process_models import ProcessSnapshot
from wintrace.config import settings
from wintrace.storage.models import SystemHistoryPoint

Priority = Literal["high", "medium", "low"]


class Recommendation(BaseModel):
    code: str
    category: str
    priority: Priority
    title: str
    evidence: list[str]
    action: str
    expected_benefit: str


class RecommendationReport(BaseModel):
    timestamp: datetime
    recommendations: list[Recommendation]
    warnings: list[str] = Field(default_factory=list)

    @property
    def total_recommendations(self) -> int:
        return len(self.recommendations)


def sustained_usage(
    values: list[float],
    threshold: float,
    minimum_samples: int = 5,
    required_fraction: float = 0.8,
) -> bool:
    if len(values) < minimum_samples:
        return False

    high_samples = sum(value >= threshold for value in values)

    return high_samples / len(values) >= required_fraction


class RecommendationEngine:
    def generate(
        self,
        latest: TelemetrySnapshot,
        history: list[SystemHistoryPoint],
        processes: ProcessSnapshot | None = None,
        power: PowerSnapshot | None = None,
    ) -> RecommendationReport:
        recommendations: list[Recommendation] = []
        warnings: list[str] = []

        ordered = sorted(
            history,
            key=lambda point: point.timestamp,
        )

        recent = [
            point
            for point in ordered
            if 0 <= (latest.timestamp - point.timestamp).total_seconds() <= 120
        ]

        cpu_values = [point.cpu_percent for point in recent]

        memory_values = [point.memory_percent for point in recent]

        if len(recent) < 5:
            warnings.append("Insufficient recent samples for sustained usage analysis.")

        if sustained_usage(
            cpu_values,
            settings.cpu_warning_percent,
        ):
            recommendations.append(
                Recommendation(
                    code="CPU_HIGH",
                    category="cpu",
                    priority="high",
                    title="Investigate sustained high CPU usage",
                    evidence=[
                        f"Current CPU: {latest.cpu.utilization_percent:.1f}%",
                        f"Recent samples: {len(cpu_values)}",
                        (f"Average CPU: {sum(cpu_values) / len(cpu_values):.1f}%"),
                    ],
                    action=(
                        "Inspect CPU-intensive processes in Task Manager. "
                        "Close unnecessary applications after saving work. "
                        "Use an ETW trace if high usage persists."
                    ),
                    expected_benefit=(
                        "Potentially lower CPU contention and improve responsiveness."
                    ),
                )
            )

        if sustained_usage(
            memory_values,
            settings.memory_warning_percent,
        ):
            recommendations.append(
                Recommendation(
                    code="MEMORY_HIGH",
                    category="memory",
                    priority="high",
                    title="Reduce sustained memory pressure",
                    evidence=[
                        f"Current memory: {latest.memory.utilization_percent:.1f}%",
                        (f"Available memory: {latest.memory.available_bytes / 1024**3:.2f} GiB"),
                        f"Recent samples: {len(memory_values)}",
                    ],
                    action=(
                        "Review memory-intensive applications and browser tabs. "
                        "Close unused applications and investigate recurring "
                        "memory growth."
                    ),
                    expected_benefit=("Potentially reduce paging and memory contention."),
                )
            )

        for disk in latest.disks:
            if disk.utilization_percent < settings.disk_warning_percent:
                continue

            recommendations.append(
                Recommendation(
                    code=f"DISK_CAPACITY:{disk.mountpoint}",
                    category="storage",
                    priority="high" if disk.utilization_percent >= 95 else "medium",
                    title=f"Free storage space on {disk.mountpoint}",
                    evidence=[
                        f"Used capacity: {disk.utilization_percent:.1f}%",
                        f"Free capacity: {disk.free_bytes / 1024**3:.2f} GiB",
                    ],
                    action=(
                        "Review Windows Storage settings, temporary files "
                        "and unused applications. Back up important files "
                        "before removing them."
                    ),
                    expected_benefit=("Increase available space for updates and temporary files."),
                )
            )

        if processes is not None:
            process_age = (latest.timestamp - processes.timestamp).total_seconds()

            if abs(process_age) > 30:
                warnings.append("Process telemetry is stale; process recommendations skipped.")

            else:
                candidates = [
                    process
                    for process in processes.processes
                    if process.cpu_percent is not None
                    and process.cpu_percent >= 20
                    and process.pid > 4
                ]

                candidates.sort(
                    key=lambda process: process.cpu_percent or 0,
                    reverse=True,
                )

                for process in candidates[:3]:
                    recommendations.append(
                        Recommendation(
                            code=f"PROCESS_CPU:{process.pid}",
                            category="process",
                            priority="medium",
                            title=f"Review CPU activity of {process.name}",
                            evidence=[
                                f"Process ID: {process.pid}",
                                f"CPU usage: {process.cpu_percent:.1f}%",
                            ],
                            action=(
                                "Identify the application and verify whether "
                                "its current workload is expected. Do not "
                                "terminate unfamiliar or system-critical processes."
                            ),
                            expected_benefit=("Identify potentially avoidable CPU consumption."),
                        )
                    )

        if power is not None:
            power_age = (latest.timestamp - power.timestamp).total_seconds()

            if abs(power_age) > 120:
                warnings.append("Power telemetry is stale; power recommendations skipped.")

            else:
                battery = power.battery

                if (
                    battery.available
                    and battery.plugged_in is False
                    and battery.charge_percent is not None
                    and battery.charge_percent <= 30
                ):
                    recommendations.append(
                        Recommendation(
                            code="BATTERY_LOW",
                            category="power",
                            priority="medium",
                            title="Reduce battery consumption",
                            evidence=[
                                f"Battery charge: {battery.charge_percent:.1f}%",
                                "Device is operating on battery power.",
                            ],
                            action=(
                                "Consider Windows Energy Saver, lower screen "
                                "brightness and pause unnecessary background workloads."
                            ),
                            expected_benefit=("Potentially extend remaining battery runtime."),
                        )
                    )

                plan = power.active_power_plan

                if (
                    battery.available
                    and battery.plugged_in is False
                    and plan is not None
                    and "high performance" in plan.name.lower()
                ):
                    recommendations.append(
                        Recommendation(
                            code="POWER_PLAN",
                            category="power",
                            priority="low",
                            title="Review the active power plan",
                            evidence=[
                                f"Active power plan: {plan.name}",
                                "Device is operating on battery power.",
                            ],
                            action=(
                                "Consider a balanced or energy-efficient power "
                                "configuration when maximum performance is unnecessary."
                            ),
                            expected_benefit=("Potentially reduce energy consumption."),
                        )
                    )

        priorities = {
            "high": 0,
            "medium": 1,
            "low": 2,
        }

        recommendations.sort(
            key=lambda item: (
                priorities[item.priority],
                item.category,
                item.code,
            )
        )

        return RecommendationReport(
            timestamp=datetime.now(UTC),
            recommendations=recommendations,
            warnings=warnings,
        )
