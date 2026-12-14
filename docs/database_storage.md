# SQLite Telemetry Storage

WinTrace uses SQLite for persistent local telemetry storage.

The database is stored under data/wintrace.db.

## Database configuration

- Write-ahead logging (WAL)
- Foreign-key enforcement
- Ten-second busy timeout
- NORMAL synchronous mode
- Transactional writes
- Version-controlled schema migrations

Connections are opened per operation and explicitly closed.

## Schema

The database contains seven primary tables:

- system_snapshots
- process_snapshots
- hardware_snapshots
- power_snapshots
- windows_events
- trace_analyses
- cpu_experiments

Frequently queried metrics are stored in indexed relational
columns. Complete validated snapshots are retained as JSON.

## Repository layer

The storage layer separates database operations from
collectors, diagnostic engines and application interfaces.

System telemetry supports:

- Single inserts
- Transactional batch inserts
- Latest snapshot retrieval
- Historical time-range queries
- CPU and memory aggregates

Device telemetry supports process, hardware and power
snapshot persistence.

Windows events use a SHA-256 identity key and a database
unique constraint to prevent repeated event insertion.

CPU trace experiments use unique session identifiers.

## Timestamp handling

All indexed timestamps are normalized to UTC with
consistent microsecond precision.

Timezone-naive timestamps are rejected.

## Transactions and concurrency

Write operations use BEGIN IMMEDIATE transactions.

Failed transactions are rolled back.

WAL permits readers to access committed data while
another connection holds a write transaction.

SQLite still permits only one writer at a time.

## Retention

Routine telemetry and Windows events support configurable
retention periods.

Records older than the cutoff are deleted transactionally.

Trace analyses and CPU experiments are retained separately.

Automatic scheduled retention will be integrated with
the background collector.

Deleting rows does not immediately shrink the database file.

## Backup

SQLite's native backup API creates consistent database
copies without manually copying active WAL files.

## Usage

Initialize the database:

    python -m scripts.init_database

Collect telemetry:

    python -m scripts.collect_to_database --samples 10 --interval 2

Import ETW reports:

    python -m scripts.import_trace_reports

Query historical telemetry:

    python -m scripts.query_database --hours 24

Benchmark database performance:

    python -m scripts.benchmark_database --records 10000

Inspect storage:

    python -m scripts.manage_database stats

Create a backup:

    python -m scripts.manage_database backup

## Performance measurements

The benchmark uses synthetic copies of a real telemetry
snapshot in an isolated temporary database.

It measures batch insertion throughput, historical query
latency, aggregate query latency and individual versus
batch transaction performance.

Measurements depend on hardware, filesystem caching,
database size and concurrent system activity.

Synthetic benchmark records are not inserted into the
production telemetry database.

## Limitations

Process snapshots are stored as structured JSON rather
than individual indexed process rows.

System and process snapshot inserts use separate
transactions in the collection script.

Trace analysis imports are deduplicated by the importer,
not by a database-level unique constraint.

The database is intended for single-device local
monitoring, not distributed multi-user workloads.

Raw ETL files are stored separately from the database.

Database records may contain device-specific information.
The data directory and database backups are excluded
from Git.
