import sqlite3
from contextlib import closing
from pathlib import Path


class DatabaseCopy:
    """Copies of the database from before an update, for going back to an older version."""

    @staticmethod
    def path(database: Path, schema_version: str) -> Path:
        return database.with_name(f"{database.stem}-before-update-{schema_version}{database.suffix}")

    @staticmethod
    def make(database: Path, schema_version: str) -> None:
        target = DatabaseCopy.path(database, schema_version)
        with closing(sqlite3.connect(database)) as source, closing(sqlite3.connect(target)) as copy:
            source.backup(copy)
