from typing import TYPE_CHECKING

from patera.database.sql import SqlDatabase
from patera.migrate import Migrate

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkbenchDb(SqlDatabase["App"], Migrate["App"]):
    """The SQLite database with collections, environments and history."""

    __db_name__ = "workbench"
