# Windows Event Log and Reliability Analysis

WinTrace collects Windows reliability events using the
native Windows Event Log API through pywin32.

## Supported channels

- System
- Application

Security and other sensitive event channels are not
collected.

## Collection

The collector uses EvtQuery, EvtNext and EvtRender to
retrieve structured Windows event XML.

Queries use bounded time windows and per-channel limits.

Native query and event handles are explicitly closed.

## Event classification

Classification uses both the provider name and event ID.

An event ID alone is not sufficient because different
providers may reuse the same numeric identifier.

Supported categories include:

- Application crashes and hangs
- Unexpected shutdowns
- System crashes
- Hardware errors
- Storage errors
- Driver errors
- Service failures
- Resource exhaustion

Unrecognized events remain in the other category.

## Reliability analysis

The analyzer calculates:

- Severity distribution
- Category distribution
- Recurring event frequencies
- Temporally associated incident groups
- Collection completeness

Recurring events are grouped by provider and event ID.

Selected related events are grouped within a configurable
time window.

Temporal association does not establish causation.

## Usage

Analyze the previous 24 hours:

    python -m scripts.inspect_events --hours 24

Generate a seven-day report:

    python -m scripts.inspect_events --hours 168 --limit 2000 --export

Analyze exported data:

    python -m scripts.analyze_reliability

## Privacy

Event data may contain application names, local paths
and other device-specific information.

Raw reports are stored locally under data/reports and
excluded from Git.

Synthetic XML fixtures are used for unit tests.

## Limitations

Windows Event Logs do not capture every possible failure.

Some logs may be unavailable because of permissions,
retention settings or operating system configuration.

Event classification is based on selected known providers
and identifiers, rather than every Windows event type.

Event messages are not resolved through publisher metadata
in this implementation. Structured XML data is retained.

A Kernel-Power event does not identify the root cause
of an unexpected shutdown.

Warnings and errors do not automatically indicate a
defective device.

The absence of recorded failures does not establish
perfect reliability.

WinTrace does not clear event logs, change Windows
settings or automatically repair detected problems.
