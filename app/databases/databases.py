from typing import TYPE_CHECKING, ClassVar

from patera.database.sql import SqlDatabaseManager

from .workbench_db import WorkbenchDb

if TYPE_CHECKING:
    from app import App  # noqa: F401


class Databases(SqlDatabaseManager["App"]):
    databases: ClassVar[list[type[WorkbenchDb]]] = [WorkbenchDb]
