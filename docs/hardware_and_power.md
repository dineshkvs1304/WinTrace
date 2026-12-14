# Hardware and Power Monitoring

WinTrace uses Windows CIM/WMI interfaces, psutil and
powercfg to inspect hardware and power information.

All monitoring operations are read-only.

## Hardware inventory

The inventory includes:

- Device manufacturer and model
- Operating system and build number
- Processor specifications
- Physical memory modules
- Storage devices
- Graphics adapters and driver versions
- BIOS manufacturer and version

## Windows management interfaces

Hardware inventory is obtained through:

- Win32_ComputerSystem
- Win32_OperatingSystem
- Win32_Processor
- Win32_PhysicalMemory
- Win32_DiskDrive
- Win32_VideoController
- Win32_BIOS

Battery information is obtained through supported classes
in the root/wmi namespace.

## Battery health

Battery health is calculated as:

    Full charge capacity / Design capacity * 100

Battery wear is calculated as:

    max(0, 100 - Battery health)

Battery health can exceed 100 percent when the reported
full-charge capacity exceeds the nominal design capacity.

Battery records are joined using their instance names
to prevent mixing measurements from different batteries.

## Power telemetry

The power collector provides:

- Charge percentage
- AC connection status
- Estimated remaining battery time
- Charging and discharging status
- Battery voltage
- Battery-reported charge and discharge rates
- Remaining capacity
- Active Windows power plan

## Units

- Memory and storage capacity: bytes
- Battery capacity: milliwatt-hours
- Battery voltage: millivolts
- Battery power rate: milliwatts
- Remaining battery time: seconds

Battery capacity and power units depend on the underlying
driver reporting absolute rather than relative values.

## Failure handling

Unsupported or inaccessible measurements are represented
as null.

Unknown Windows counter sentinel values are discarded.

Management queries use bounded subprocess timeouts.

The collector continues when optional hardware information
is unavailable.

## Usage

Inspect hardware and power:

    python -m scripts.inspect_hardware

Export JSON:

    python -m scripts.inspect_hardware --json

Run the battery experiment:

    python -m scripts.sample_power --samples 5 --interval 3

## Limitations

Battery health and power readings depend on hardware,
firmware and Windows driver support.

Battery discharge rates are not equivalent to CPU package
power measurements.

The collector does not estimate missing power values.

CIM clock speed properties are reported hardware values,
not precise instantaneous CPU frequency measurements.

Memory speed fields preserve the Windows-reported values.

Hardware inventory queries are relatively expensive and
should not run at the same frequency as CPU telemetry.

Power telemetry also has a separate sampling cost because
it invokes Windows management queries.

Advanced battery status is reported only when exactly one
active battery can be identified.

WinTrace does not modify firmware, change power plans,
disable services or alter system settings.

Raw hardware inventory and battery reports remain local
and are excluded from Git.
