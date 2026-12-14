import argparse
from datetime import UTC, datetime

from wintrace.config import settings
from wintrace.storage.store import TelemetryStore


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect and maintain WinTrace storage.")

    parser.add_argument(
        "action",
        choices=[
            "stats",
            "integrity",
            "backup",
            "checkpoint",
            "purge",
        ],
    )

    parser.add_argument(
        "--days",
        type=int,
        default=settings.retention_days,
    )

    parser.add_argument(
        "--confirm",
        action="store_true",
    )

    args = parser.parse_args()

    store = TelemetryStore()

    if args.action == "stats":
        stats = store.maintenance.statistics()

        print(stats.model_dump_json(indent=2))

    elif args.action == "integrity":
        integrity_ok = store.database.integrity_check()

        print(f"Database integrity: {integrity_ok}")

        if not integrity_ok:
            raise SystemExit(1)

    elif args.action == "backup":
        timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")

        destination = settings.data_dir / "backups" / f"wintrace-{timestamp}.db"

        path = store.maintenance.backup(destination)

        print(f"Backup created: {path}")

    elif args.action == "checkpoint":
        busy, frames, checkpointed = store.database.checkpoint()

        print(f"Busy: {busy}")
        print(f"WAL frames: {frames}")
        print(f"Checkpointed frames: {checkpointed}")

    elif args.action == "purge":
        if not args.confirm:
            raise SystemExit("Deletion requires --confirm")

        retention_result = store.maintenance.purge_expired(
            retention_days=args.days,
        )

        print(retention_result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
