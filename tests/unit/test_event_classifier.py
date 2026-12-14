import pytest

from wintrace.diagnostics.event_classifier import (
    classify_event,
    classify_severity,
)


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (0, "unknown"),
        (1, "critical"),
        (2, "error"),
        (3, "warning"),
        (4, "information"),
        (5, "verbose"),
        (99, "unknown"),
    ],
)
def test_severity(
    level: int,
    expected: str,
) -> None:
    assert classify_severity(level) == expected


@pytest.mark.parametrize(
    ("provider", "event_id", "expected"),
    [
        ("Application Error", 1000, "application_crash"),
        ("Application Hang", 1002, "application_hang"),
        (
            "Microsoft-Windows-Kernel-Power",
            41,
            "unexpected_shutdown",
        ),
        ("EventLog", 6008, "unexpected_shutdown"),
        ("BugCheck", 1001, "system_crash"),
        (
            "Microsoft-Windows-WER-SystemErrorReporting",
            1001,
            "system_crash",
        ),
        (
            "Microsoft-Windows-WHEA-Logger",
            18,
            "hardware_error",
        ),
        (
            "Microsoft-Windows-WHEA-Logger",
            19,
            "hardware_error",
        ),
        ("disk", 7, "storage_error"),
        ("stornvme", 129, "storage_error"),
        ("Ntfs", 55, "storage_error"),
        ("Display", 4101, "driver_error"),
        (
            "Microsoft-Windows-Kernel-PnP",
            219,
            "driver_error",
        ),
        (
            "Service Control Manager",
            7031,
            "service_failure",
        ),
        (
            "Microsoft-Windows-Resource-Exhaustion-Detector",
            2004,
            "resource_exhaustion",
        ),
        ("Unknown Provider", 1000, "other"),
        ("DistributedCOM", 10016, "other"),
        ("Application Error", 9999, "other"),
        (" APPLICATION ERROR ", 1000, "application_crash"),
    ],
)
def test_event_classification(
    provider: str,
    event_id: int,
    expected: str,
) -> None:
    assert classify_event(provider, event_id) == expected
