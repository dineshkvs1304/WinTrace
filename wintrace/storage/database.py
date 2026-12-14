import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from wintrace.config import settings
from wintrace.storage.schema import (
    MIGRATIONS,
    SCHEMA_VERSION,
)


class DatabaseError(RuntimeError):
    """Raised when database initialization fails."""


class Database:
    def __init__(
        self,
        path: Path | None = None,
    ) -> None:
        self.path = path or settings.database_path

    @contextmanager
    def connection(
        self,
    ) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        connection = sqlite3.connect(
            self.path,
            timeout=10.0,
        )

        connection.row_factory = sqlite3.Row

        try:
            connection.execute("PRAGMA foreign_keys = ON")

            connection.execute("PRAGMA busy_timeout = 10000")

            connection.execute("PRAGMA synchronous = NORMAL")

            yield connection

        finally:
            connection.close()

    @contextmanager
    def transaction(
        self,
    ) -> Iterator[sqlite3.Connection]:
        with self.connection() as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")

                yield connection

                connection.commit()

            except BaseException:
                connection.rollback()
                raise

    def initialize(self) -> None:
        with self.connection() as connection:
            mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]

            if str(mode).casefold() != "wal":
                raise DatabaseError("Could not enable WAL journal mode")

        with self.transaction() as connection:
            current_version = int(connection.execute("PRAGMA user_version").fetchone()[0])

            if current_version > SCHEMA_VERSION:
                raise DatabaseError("Database schema is newer than this application")

            for version in range(
                current_version + 1,
                SCHEMA_VERSION + 1,
            ):
                statements = MIGRATIONS.get(version)

                if statements is None:
                    raise DatabaseError(f"Missing migration: {version}")

                for statement in statements:
                    connection.execute(statement)

                connection.execute(f"PRAGMA user_version = {version}")

    def schema_version(self) -> int:
        with self.connection() as connection:
            return int(connection.execute("PRAGMA user_version").fetchone()[0])

    def integrity_check(self) -> bool:
        with self.connection() as connection:
            result = connection.execute("PRAGMA integrity_check").fetchall()

        return len(result) == 1 and result[0][0] == "ok"

    def checkpoint(self) -> tuple[int, int, int]:
        with self.connection() as connection:
            row = connection.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()

        return (
            int(row[0]),
            int(row[1]),
            int(row[2]),
        )
