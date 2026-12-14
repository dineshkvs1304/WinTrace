SCHEMA_VERSION = 1

MIGRATIONS: dict[int, tuple[str, ...]] = {
    1: (
        """
        CREATE TABLE system_snapshots (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            cpu_percent REAL NOT NULL
                CHECK(cpu_percent BETWEEN 0 AND 100),
            memory_percent REAL NOT NULL
                CHECK(memory_percent BETWEEN 0 AND 100),
            memory_used_bytes INTEGER NOT NULL,
            process_count INTEGER NOT NULL,
            disk_read_bps REAL,
            disk_write_bps REAL,
            network_sent_bps REAL,
            network_received_bps REAL,
            collection_duration_ms REAL NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE process_snapshots (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            process_count INTEGER NOT NULL,
            collection_duration_ms REAL NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE hardware_snapshots (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE power_snapshots (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            battery_percent REAL,
            plugged_in INTEGER,
            discharge_rate_mw INTEGER,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE windows_events (
            id INTEGER PRIMARY KEY,
            event_key TEXT NOT NULL UNIQUE,
            timestamp TEXT NOT NULL,
            channel TEXT NOT NULL,
            provider TEXT NOT NULL,
            event_id INTEGER NOT NULL,
            record_id INTEGER,
            severity TEXT NOT NULL,
            category TEXT NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE trace_analyses (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            source_file TEXT NOT NULL,
            total_events INTEGER NOT NULL,
            unique_event_types INTEGER NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE cpu_experiments (
            id INTEGER PRIMARY KEY,
            session_id TEXT NOT NULL UNIQUE,
            timestamp TEXT NOT NULL,
            worker_count INTEGER NOT NULL,
            baseline_cpu REAL NOT NULL,
            workload_cpu REAL NOT NULL,
            recovery_cpu REAL NOT NULL,
            payload TEXT NOT NULL
        )
        """,
        """
        CREATE INDEX idx_system_timestamp
        ON system_snapshots(timestamp)
        """,
        """
        CREATE INDEX idx_process_timestamp
        ON process_snapshots(timestamp)
        """,
        """
        CREATE INDEX idx_hardware_timestamp
        ON hardware_snapshots(timestamp)
        """,
        """
        CREATE INDEX idx_power_timestamp
        ON power_snapshots(timestamp)
        """,
        """
        CREATE INDEX idx_event_timestamp
        ON windows_events(timestamp)
        """,
        """
        CREATE INDEX idx_event_category_timestamp
        ON windows_events(category, timestamp)
        """,
        """
        CREATE INDEX idx_event_provider_id
        ON windows_events(provider, event_id)
        """,
        """
        CREATE INDEX idx_trace_timestamp
        ON trace_analyses(timestamp)
        """,
        """
        CREATE INDEX idx_experiment_timestamp
        ON cpu_experiments(timestamp)
        """,
    ),
}
