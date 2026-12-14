import argparse

from wintrace.collectors.hardware import HardwareCollector
from wintrace.collectors.hardware_models import (
    HardwareSnapshot,
    PowerSnapshot,
)
from wintrace.collectors.power import PowerCollector


def display(value: object) -> str:
    return "Unavailable" if value is None else str(value)


def format_capacity(value: int | None) -> str:
    if value is None:
        return "Unavailable"

    return f"{value / 1024**3:.2f} GiB"


def print_hardware(snapshot: HardwareSnapshot) -> None:
    device = snapshot.device

    print("\n===== WINTRACE HARDWARE INVENTORY =====")

    print("\n[DEVICE]")
    print(f"Manufacturer: {display(device.manufacturer)}")
    print(f"Model: {display(device.model)}")
    print(f"Architecture: {display(device.architecture)}")
    print(f"Operating system: {display(device.operating_system)}")
    print(f"OS build: {display(device.os_build)}")
    print(f"Physical RAM: {format_capacity(device.total_memory_bytes)}")

    print("\n[PROCESSORS]")

    for processor in snapshot.processors:
        print(f"Name: {display(processor.name)}")
        print(f"Physical cores: {display(processor.physical_cores)}")
        print(f"Logical processors: {display(processor.logical_processors)}")
        print(f"Maximum clock MHz: {display(processor.max_clock_mhz)}")
        print(f"L3 cache KiB: {display(processor.l3_cache_kib)}")

    print("\n[MEMORY MODULES]")

    for index, module in enumerate(snapshot.memory_modules, 1):
        print(
            f"Module {index}: "
            f"{format_capacity(module.capacity_bytes)} | "
            f"Speed: {display(module.configured_speed_mhz)} | "
            f"{display(module.manufacturer)}"
        )

    print("\n[STORAGE DEVICES]")

    for disk in snapshot.storage_devices:
        print(
            f"{display(disk.model)} | "
            f"{format_capacity(disk.capacity_bytes)} | "
            f"{display(disk.interface_type)}"
        )

    print("\n[GRAPHICS DEVICES]")

    for gpu in snapshot.graphics_devices:
        print(f"{display(gpu.name)} | Driver: {display(gpu.driver_version)}")

    print("\n[BIOS]")

    if snapshot.bios is not None:
        print(f"Manufacturer: {display(snapshot.bios.manufacturer)}")
        print(f"Version: {display(snapshot.bios.version)}")

    print("\n[BATTERY HEALTH]")

    if not snapshot.battery_health:
        print("Battery health information unavailable")

    for battery in snapshot.battery_health:
        print(f"Design capacity mWh: {display(battery.design_capacity_mwh)}")
        print(f"Full charge capacity mWh: {display(battery.full_charge_capacity_mwh)}")
        print(f"Health percent: {display(battery.health_percent)}")
        print(f"Wear percent: {display(battery.wear_percent)}")
        print(f"Cycle count: {display(battery.cycle_count)}")

    print(f"\nInventory collection time: {snapshot.collection_duration_ms:.2f} ms")

    for warning in snapshot.warnings:
        print(f"Warning: {warning}")


def print_power(snapshot: PowerSnapshot) -> None:
    battery = snapshot.battery

    print("\n===== WINTRACE POWER TELEMETRY =====")

    print(f"Battery available: {battery.available}")
    print(f"Charge percent: {display(battery.charge_percent)}")
    print(f"AC connected: {display(battery.plugged_in)}")
    print(f"Charging: {display(battery.charging)}")
    print(f"Discharging: {display(battery.discharging)}")
    print(f"Voltage mV: {display(battery.voltage_mv)}")
    print(f"Charge rate mW: {display(battery.charge_rate_mw)}")
    print(f"Discharge rate mW: {display(battery.discharge_rate_mw)}")
    print(f"Remaining seconds: {display(battery.remaining_seconds)}")

    if snapshot.active_power_plan is not None:
        print(f"Active power plan: {snapshot.active_power_plan.name}")

    print(f"Power collection time: {snapshot.collection_duration_ms:.2f} ms")

    for warning in snapshot.warnings:
        print(f"Warning: {warning}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Windows hardware and power information.")

    parser.add_argument("--json", action="store_true")

    args = parser.parse_args()

    hardware = HardwareCollector().collect()
    power = PowerCollector().collect()

    if args.json:
        import json

        print(
            json.dumps(
                {
                    "hardware": hardware.model_dump(mode="json"),
                    "power": power.model_dump(mode="json"),
                },
                indent=2,
            )
        )

    else:
        print_hardware(hardware)
        print_power(power)

        print("\n===== HARDWARE INSPECTION FINISHED =====")


if __name__ == "__main__":
    main()
