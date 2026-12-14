# Windows Performance Tracing

WinTrace integrates Event Tracing for Windows through
Windows Performance Recorder and tracerpt.

## Architecture

    Windows ETW providers
            |
    Windows Performance Recorder
            |
         ETL file
            |
         tracerpt
            |
         CSV file
            |
    Streaming trace analyzer
            |
        JSON report

## Supported recording profiles

- CPU
- GeneralProfile
- DiskIO
- FileIO

Profile availability depends on the installed Windows
Performance Recorder configuration.

## Recording lifecycle

The recorder manages:

- Session creation
- Recording startup
- Trace finalization
- Output validation
- Recording cancellation
- Command failures and timeouts

The application only attempts to cancel recordings that
it successfully started.

Recording uses WPR memory mode by default.

## Controlled CPU experiment

The experiment records three stages:

1. Baseline system activity
2. Controlled multiprocessing CPU workload
3. Post-workload recovery

CPU utilization is sampled using psutil at approximately
one-second intervals.

The measurements are collected alongside ETW recording.

The workload uses bounded durations and worker counts.

## Trace analysis

ETL files are converted to CSV using tracerpt.

CSV analysis processes records incrementally.

The analyzer calculates:

- Total event rows
- Unique event type groups
- Provider or event identity frequencies
- Relative event frequencies
- Analysis duration
- Trace CSV size

## Commands

Record a CPU trace:

    python -m scripts.record_trace --workers 2 --duration 10

Record a higher-intensity workload:

    python -m scripts.record_trace --workers 4 --duration 10

Analyze the latest existing CSV trace:

    python -m scripts.analyze_trace

Compare completed experiments:

    python -m scripts.compare_traces

## Permissions

WPR recording may require administrator privileges.

Ordinary analysis of existing trace files does not
require elevated privileges.

## Privacy

ETL and CSV traces may contain process names, file paths
and other device-specific information.

Raw traces and experiment reports remain local.

Generated data must not be committed to Git.

## Limitations

Event frequencies are not equivalent to CPU time.

The current analyzer does not resolve sampled call stacks,
debug symbols or per-function CPU consumption.

Some tracerpt schemas expose event names rather than
dedicated provider names. These groups are identified
as fallback event identities.

Memory-mode tracing may lose or overwrite events under
heavy workloads. Event completeness is not guaranteed.

CPU utilization measurements are system-wide and can
include unrelated background activity.

Experiments do not establish causal performance
improvements without repeated controlled measurements.

Windows Performance Analyzer can be used separately
for deeper stack and scheduling analysis.
