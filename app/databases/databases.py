from typing import TYPE_CHECKING

from patera.database.sql import SqlDatabaseManager

from .workbench_db import WorkbenchDb

if TYPE_CHECKING:
    from app import App


class Databases(SqlDatabaseManager["App"]):
    databases = [WorkbenchDb]
