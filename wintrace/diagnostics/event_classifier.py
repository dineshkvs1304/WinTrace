from wintrace.collectors.event_models import (
    EventCategory,
    EventSeverity,
)


def classify_severity(level: int) -> EventSeverity:
    levels: dict[int, EventSeverity] = {
        1: "critical",
        2: "error",
        3: "warning",
        4: "information",
        5: "verbose",
    }

    return levels.get(level, "unknown")


def classify_event(
    provider: str,
    event_id: int,
) -> EventCategory:
    name = provider.strip().casefold()

    if name == "application error" and event_id == 1000:
        return "application_crash"

    if name == "application hang" and event_id == 1002:
        return "application_hang"

    if name == "microsoft-windows-kernel-power" and event_id == 41:
        return "unexpected_shutdown"

    if name == "eventlog" and event_id == 6008:
        return "unexpected_shutdown"

    if (
        name
        in {
            "microsoft-windows-wer-systemerrorreporting",
            "bugcheck",
        }
        and event_id == 1001
    ):
        return "system_crash"

    if name == "microsoft-windows-whea-logger" and event_id in {1, 17, 18, 19, 20, 46, 47}:
        return "hardware_error"

    if name in {
        "disk",
        "ntfs",
        "microsoft-windows-ntfs",
        "storahci",
        "stornvme",
        "storport",
        "microsoft-windows-storport",
        "iastorac",
        "iastoravc",
    } and event_id in {7, 11, 15, 51, 55, 57, 98, 129, 140, 153, 157}:
        return "storage_error"

    if name == "display" and event_id == 4101:
        return "driver_error"

    if name == "microsoft-windows-kernel-pnp" and event_id == 219:
        return "driver_error"

    if name == "service control manager" and event_id in {
        7000,
        7001,
        7009,
        7011,
        7023,
        7024,
        7031,
        7034,
    }:
        return "service_failure"

    if name == "microsoft-windows-resource-exhaustion-detector" and event_id == 2004:
        return "resource_exhaustion"

    return "other"
