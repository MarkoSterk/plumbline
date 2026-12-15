from patera.database.sql import SqlDatabaseConfig
from patera.migrate import MigrateConfig


class WorkbenchDbConfig(SqlDatabaseConfig, MigrateConfig):
    """Connection and migration settings of the workbench database."""
