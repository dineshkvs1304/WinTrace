import subprocess
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from wintrace.collectors.power import PowerCollector
from wintrace.collectors.power_plan import (
    PowerPlanError,
    get_active_power_plan,
    parse_power_plan,
)
from wintrace.collectors.windows_cim import WindowsQueryError

PLAN_OUTPUT = "Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e (Balanced)"


def fake_battery() -> SimpleNamespace:
    return SimpleNamespace(
        percent=80.0,
        power_plugged=False,
        secsleft=7200,
    )


def test_parse_power_plan() -> None:
    plan = parse_power_plan(PLAN_OUTPUT)

    assert plan.name == "Balanced"
    assert plan.guid == "381b4222-f694-41f0-9685-ff5bb260df2e"


def test_invalid_power_plan() -> None:
    with pytest.raises(PowerPlanError):
        parse_power_plan("Invalid output")


def test_active_power_plan() -> None:
    result = subprocess.CompletedProcess(
        args=["powercfg.exe"],
        returncode=0,
        stdout=PLAN_OUTPUT,
        stderr="",
    )

    with patch(
        "wintrace.collectors.power_plan.subprocess.run",
        return_value=result,
    ):
        assert get_active_power_plan().name == "Balanced"


def test_power_plan_timeout() -> None:
    with patch(
        "wintrace.collectors.power_plan.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd="powercfg.exe",
            timeout=5,
        ),
    ):
        with pytest.raises(PowerPlanError):
            get_active_power_plan()


def test_device_without_battery() -> None:
    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=None,
    ):
        battery = PowerCollector().collect_battery([])

    assert battery.available is False


def test_battery_read_failure() -> None:
    warnings: list[str] = []

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        side_effect=OSError("Unavailable"),
    ):
        battery = PowerCollector().collect_battery(warnings)

    assert battery.available is False
    assert warnings


def test_advanced_battery_telemetry() -> None:
    client = MagicMock()

    client.query.return_value = [
        {
            "Active": True,
            "Charging": False,
            "Discharging": True,
            "Voltage": 11500,
            "ChargeRate": 0,
            "DischargeRate": 8500,
            "RemainingCapacity": 32000,
        }
    ]

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=fake_battery(),
    ):
        battery = PowerCollector(client).collect_battery([])

    assert battery.available
    assert battery.charge_percent == 80.0
    assert battery.plugged_in is False
    assert battery.discharging is True
    assert battery.discharge_rate_mw == 8500
    assert battery.remaining_seconds == 7200


def test_advanced_metrics_unavailable() -> None:
    client = MagicMock()
    client.query.side_effect = WindowsQueryError("Unsupported")

    warnings: list[str] = []

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=fake_battery(),
    ):
        battery = PowerCollector(client).collect_battery(warnings)

    assert battery.available
    assert battery.charge_percent == 80.0
    assert battery.discharge_rate_mw is None
    assert warnings


def test_unknown_remaining_time() -> None:
    client = MagicMock()
    client.query.return_value = []

    source = fake_battery()
    source.secsleft = -2

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=source,
    ):
        battery = PowerCollector(client).collect_battery([])

    assert battery.remaining_seconds is None


def test_unknown_rate_sentinel() -> None:
    client = MagicMock()

    client.query.return_value = [
        {
            "Active": True,
            "DischargeRate": 4294967295,
            "Voltage": 4294967295,
        }
    ]

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=fake_battery(),
    ):
        battery = PowerCollector(client).collect_battery([])

    assert battery.discharge_rate_mw is None
    assert battery.voltage_mv is None


def test_multiple_active_batteries() -> None:
    client = MagicMock()

    client.query.return_value = [
        {"Active": True, "DischargeRate": 5000},
        {"Active": True, "DischargeRate": 6000},
    ]

    warnings: list[str] = []

    with patch(
        "wintrace.collectors.power.psutil.sensors_battery",
        return_value=fake_battery(),
    ):
        battery = PowerCollector(client).collect_battery(warnings)

    assert battery.discharge_rate_mw is None
    assert warnings


def test_power_snapshot() -> None:
    client = MagicMock()
    client.query.return_value = []

    with (
        patch(
            "wintrace.collectors.power.psutil.sensors_battery",
            return_value=fake_battery(),
        ),
        patch(
            "wintrace.collectors.power.get_active_power_plan",
            return_value=parse_power_plan(PLAN_OUTPUT),
        ),
    ):
        snapshot = PowerCollector(client).collect()

    assert snapshot.active_power_plan is not None
    assert snapshot.active_power_plan.name == "Balanced"
    assert snapshot.battery.available


def test_unavailable_power_plan() -> None:
    with (
        patch(
            "wintrace.collectors.power.psutil.sensors_battery",
            return_value=None,
        ),
        patch(
            "wintrace.collectors.power.get_active_power_plan",
            side_effect=PowerPlanError("Unavailable"),
        ),
    ):
        snapshot = PowerCollector().collect()

    assert snapshot.active_power_plan is None
    assert snapshot.warnings
