from wintrace.storage.store import TelemetryStore


def main() -> None:
    store = TelemetryStore()

    statistics = store.maintenance.statistics()

    print("===== WINTRACE DATABASE INITIALIZATION =====")

    print(f"Database: {statistics.database_path}")
    print(f"Schema version: {statistics.schema_version}")
    print(f"Journal mode: {statistics.journal_mode}")

    print("\n[DATABASE TABLES]")

    for table, count in statistics.table_counts.items():
        print(f"{table}: {count} records")

    print(f"\nDatabase size: {statistics.database_size_bytes / 1024:.2f} KiB")

    integrity = store.database.integrity_check()

    print(f"Integrity check: {integrity}")

    if not integrity:
        raise SystemExit("Database integrity check failed")

    print("\n===== DATABASE INITIALIZED SUCCESSFULLY =====")


if __name__ == "__main__":
    main()
