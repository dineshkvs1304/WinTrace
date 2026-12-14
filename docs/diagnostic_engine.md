# Bottleneck Diagnostic Engine

WinTrace analyzes collected Windows telemetry using
deterministic diagnostic rules.

## Architecture

The engine consists of:

- Diagnostic configuration
- Evidence evaluation
- CPU and memory rules
- Storage and disk activity rules
- Battery rules
- Process attribution
- Reliability event correlation
- Structured report generation

## Evidence requirements

Sustained resource diagnostics require:

- At least five unique system samples
- At least eight seconds of observation
- No excessive gaps between consecutive samples
- At least 80 percent of samples crossing a threshold

Duplicate timestamps are removed before analysis.

Insufficient evidence suppresses sustained resource
findings rather than treating missing data as normal.

## Default thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| CPU utilization | 85% | 95% |
| Memory utilization | 85% | 95% |
| Storage utilization | 90% | 97% |
| Battery charge | 20% | 10% |

Additional rules:

- Available memory below 1024 MiB
- Combined disk throughput above 50 MiB/s
- Observed battery discharge rate

Thresholds are configurable heuristic defaults,
not universal hardware performance limits.

## Severity classification

Critical findings indicate severe threshold violations
or recognized critical Windows reliability events.

Warnings indicate resource pressure or reliability concerns.

Informational findings describe observations that do not
independently establish a performance problem.

## Process attribution

Processes are identified using PID and creation time.

Related processes are ranked by their maximum observed
resource consumption within the diagnostic window.

CPU percentages are normalized across logical processors.

Process attribution identifies possible contributors,
not proven root causes.

Process I/O includes operations that may not represent
physical disk activity.

## Reliability correlation

Recognized Windows reliability events are associated with
compatible diagnostic categories and observation times.

A temporal association does not establish causation.

## Running live diagnostics

    python -m scripts.run_diagnostics --samples 10 --interval 2

Include battery and event telemetry:

    python -m scripts.run_diagnostics --samples 15 --interval 2 --include-power --include-events

## Synthetic scenario validation

    python -m scripts.test_diagnostic_scenarios

Synthetic scenarios validate expected diagnostic rule behavior.

They do not measure real-world detection accuracy.

## Performance benchmarking

    python -m scripts.benchmark_diagnostics --iterations 100 --samples 1000

Benchmark results include average, median, p95, minimum
and maximum execution duration.

The benchmark excludes data collection and database retrieval.

## Limitations

High CPU utilization can represent useful computation.

Memory utilization alone does not establish memory leaks
or active paging.

Disk throughput alone does not establish disk saturation.

Battery discharge is not CPU package power.

The sustained fraction is sample-based rather than
time-weighted.

Process attribution uses observed peak values rather
than verified causal contribution.

The live diagnostic command collects a fresh observation
window. Historical database-backed diagnostic execution
is reserved for later API integration.

The engine does not modify Windows settings or terminate
processes.

A report with no findings is not proof that the system
has no performance problems.
