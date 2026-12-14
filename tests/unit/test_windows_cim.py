import subprocess
from unittest.mock import patch

import pytest

from wintrace.collectors.windows_cim import (
    CimClient,
    WindowsQueryError,
    run_powershell,
)


def test_successful_query() -> None:
    with patch(
        "wintrace.collectors.windows_cim.run_powershell",
        return_value='[{"Manufacturer":"HP"}]',
    ):
        result = CimClient().query(
            "Win32_ComputerSystem",
            ("Manufacturer",),
        )

    assert result == [{"Manufacturer": "HP"}]


def test_empty_query_result() -> None:
    with patch(
        "wintrace.collectors.windows_cim.run_powershell",
        return_value="[]",
    ):
        assert (
            CimClient().query(
                "Win32_Battery",
                ("Name",),
            )
            == []
        )


def test_invalid_json() -> None:
    with patch(
        "wintrace.collectors.windows_cim.run_powershell",
        return_value="invalid",
    ):
        with pytest.raises(WindowsQueryError, match="Invalid JSON"):
            CimClient().query(
                "Win32_Processor",
                ("Name",),
            )


@pytest.mark.parametrize(
    "payload",
    ['{"Name":"CPU"}', "[1,2]"],
)
def test_invalid_response(payload: str) -> None:
    with patch(
        "wintrace.collectors.windows_cim.run_powershell",
        return_value=payload,
    ):
        with pytest.raises(WindowsQueryError):
            CimClient().query(
                "Win32_Processor",
                ("Name",),
            )


def test_invalid_class_name() -> None:
    with pytest.raises(ValueError, match="class name"):
        CimClient().query(
            "Invalid;Command",
            ("Name",),
        )


def test_invalid_property_name() -> None:
    with pytest.raises(ValueError, match="property name"):
        CimClient().query(
            "Win32_Processor",
            ("Name;Command",),
        )


def test_invalid_namespace() -> None:
    with pytest.raises(ValueError, match="namespace"):
        CimClient().query(
            "Win32_Processor",
            ("Name",),
            namespace="root;invalid",
        )


def test_missing_properties() -> None:
    with pytest.raises(ValueError, match="property"):
        CimClient().query(
            "Win32_Processor",
            (),
        )


def test_powershell_success() -> None:
    result = subprocess.CompletedProcess(
        args=["powershell.exe"],
        returncode=0,
        stdout="  success  ",
        stderr="",
    )

    with patch(
        "wintrace.collectors.windows_cim.subprocess.run",
        return_value=result,
    ):
        assert run_powershell("Get-Date") == "success"


def test_powershell_timeout() -> None:
    with patch(
        "wintrace.collectors.windows_cim.subprocess.run",
        side_effect=subprocess.TimeoutExpired(
            cmd="powershell.exe",
            timeout=20,
        ),
    ):
        with pytest.raises(WindowsQueryError, match="timed out"):
            run_powershell("Get-Date")


def test_powershell_failure() -> None:
    with patch(
        "wintrace.collectors.windows_cim.subprocess.run",
        side_effect=subprocess.CalledProcessError(
            returncode=1,
            cmd="powershell.exe",
            stderr="Access denied",
        ),
    ):
        with pytest.raises(WindowsQueryError, match="Access denied"):
            run_powershell("Get-Date")


def test_powershell_unavailable() -> None:
    with patch(
        "wintrace.collectors.windows_cim.subprocess.run",
        side_effect=FileNotFoundError(),
    ):
        with pytest.raises(WindowsQueryError, match="launch"):
            run_powershell("Get-Date")
