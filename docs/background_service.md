# Background Telemetry Service

WinTrace provides continuous local telemetry collection
through independently scheduled background workers.

## Architecture

The service contains four primary components:

- Collector task adapters
- Periodic background workers
- Thread-safe scheduler
- Telemetry service lifecycle manager

Each worker owns its execution loop and shutdown event.

## Default collection intervals

| Collector | Interval |
|------------|----------|
| System | 2 seconds |
| Processes | 5 seconds |
| Power | 30 seconds |
| Windows events | 300 seconds |
| Hardware | 3600 seconds |
| Retention | 3600 seconds |

Intervals represent the delay after a task completes,
rather than a strict fixed-rate execution schedule.

## Scheduling

Each collector runs in an independent Python thread.

A worker executes only one instance of its task at a time.

Slow collectors do not directly block other workers.

SQLite serializes database writes while WAL allows
concurrent readers.

## Failure recovery

Collector exceptions are recorded in worker health data.

Repeated failures trigger exponential retry delays.

The default delays are 2, 4, 8, 16, 32, 64 and 120 seconds.

Successful execution resets the consecutive failure count.

Failures in one worker do not stop other workers.

## Service health

Worker health includes:

- Total executions
- Successful executions
- Failed executions
- Consecutive failures
- Records written
- Last execution duration
- Last successful execution
- Last error
- Current worker state

The service exposes an aggregate health snapshot.

## Graceful shutdown

Shutdown signals are sent to all workers before joining.

Waiting workers are interrupted immediately.

Running tasks are allowed to complete.

A shared shutdown deadline limits the join operation.

Python threads cannot be forcibly terminated safely.
A blocked task may outlive the shutdown deadline.

Collector-level subprocess timeouts help bound execution.

## Retention

Retention uses the configured database retention period.

The command-line service requires explicit
--enable-retention authorization before running cleanup.

## Running the service

Run a bounded collection session:

    python -m scripts.run_service --duration 60

Run continuous monitoring:

    python -m scripts.run_service --continuous

Run system-only monitoring:

    python -m scripts.run_service --system-only

Stop continuous monitoring using Ctrl+C.

## Failure recovery experiment

    python -m scripts.test_service_recovery

The experiment intentionally fails three executions
before allowing the worker to recover.

## Performance benchmark

    python -m scripts.benchmark_service --duration 30

The benchmark measures Python process CPU utilization,
resident memory and persisted records.

CPU utilization is normalized across logical processors.

The benchmark uses an isolated temporary database.

Only system and process collectors are enabled.

## Limitations

This is an application-managed background service,
not an installed Windows Service.

Workers are not automatically restarted if the entire
Python process terminates.

The scheduler is designed for local single-device use.

Multiple service instances are not prevented at the
operating-system level.

A successful collection may contain partial telemetry
and warnings from hardware or event sources.

The first system or process sample may lack rate metrics
because a previous counter baseline is unavailable.
