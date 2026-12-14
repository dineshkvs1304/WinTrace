# Performance Benchmarking

WinTrace includes a reusable benchmarking engine for measuring
collector, analytics and database performance.

## Measurements

- Minimum, maximum and mean execution latency
- Median, P95 and P99 latency
- Population standard deviation
- Process CPU time
- Sampled resident memory
- Operations per second

Execution latency uses a high-resolution monotonic timer.

Warm-up iterations are excluded from measured results.

Optional setup and cleanup callbacks run outside the timed workload.

## Component benchmarking

    python -m scripts.benchmark_components --iterations 20

The component benchmark measures system collection, process collection,
native Win32 collection and statistical analysis.

The statistical benchmark uses synthetic data.

## Database optimization

    python -m scripts.benchmark_optimization --records 500 --iterations 10

    python -m scripts.benchmark_optimization --records 1000 --iterations 10

Individual inserts are compared with batch insertion using identical
telemetry records and newly initialized temporary databases.

Record counts are verified after each measured workload.

The production telemetry database is not modified.

## Regression detection

Median and P95 latency are compared using a configurable tolerance.

The default tolerance is five percent.

A significant increase in either median or P95 latency is classified
as a regression.

This is a heuristic comparison rather than a statistical
significance test.

## Limitations

Resident memory is sampled before and after each workload.
It does not represent the true peak memory allocation.

CPU time measures the Python process and does not include
CPU consumption by child processes.

Native collector latency includes its intentional sampling delay.

Component workloads are not necessarily equivalent and should
not be compared as programming language performance tests.

Results are influenced by background activity, CPU frequency,
power state, caching and thermal conditions.

Database experiments execute the baseline before the candidate,
which may introduce ordering effects.

A single-device benchmark does not establish general performance
across different hardware configurations.

All published performance claims must use measured results.
