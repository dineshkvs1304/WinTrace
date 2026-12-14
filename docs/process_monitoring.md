# Process Monitoring

WinTrace provides read-only inspection of running Windows
processes and ranks them by resource consumption.

## Collected metrics

- Process ID and creation time
- Parent process ID
- Process name and status
- CPU utilization
- Working-set memory
- Virtual memory
- Memory utilization
- Thread count
- Handle count
- Process I/O throughput

## Process identity

A process is identified using its PID and creation time.

Windows may reuse a PID after a process terminates. Using
both values prevents counters from unrelated processes
being combined into a single rate calculation.

## CPU calculation

CPU utilization is normalized against the total number
of logical processors.

CPU percentage = CPU time difference / elapsed time
                 / logical processor count * 100

A single fully utilized logical processor on an eight-core
logical configuration represents approximately 12.5 percent
of total CPU capacity.

## Lifecycle tracking

The initial sample establishes a baseline.

Subsequent samples compare observed process identities to
identify newly observed and exited processes.

An inaccessible process is not automatically classified
as terminated.

## Failure handling

Processes may terminate during enumeration.

Protected Windows processes may deny access to some or
all metrics.

Unavailable metrics are represented as null, rather than
being incorrectly reported as zero.

Counter resets invalidate the affected rate sample.

## Usage

Monitor processes:

    python -m scripts.sample_processes --samples 3 --limit 10

Run the controlled CPU workload experiment:

    python -m scripts.profile_workload

## Limitations

Process lifecycle events are inferred from periodic samples.
Processes that start and exit between samples may be missed.

Newly accessible processes may be classified as newly
observed even if they were already running.

Process I/O counters may include cached and non-disk I/O.
They do not necessarily represent physical disk activity.

Working-set memory may include shared memory pages.

The sum of process memory measurements is not equivalent
to total physical memory usage.

The collector does not terminate, suspend or change the
priority of monitored processes.

Raw telemetry is stored locally and excluded from Git.
