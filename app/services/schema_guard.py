import asyncio
import sys
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from patera import Service
from patera.migrate import Migrate, MigrationsStatus, MigrationState

from app.models import Collection
from app.utils.database_copy import DatabaseCopy

if TYPE_CHECKING:
    from app import App  # noqa: F401


class SchemaGuard(Service["App"]):
    """
    Stops the start with a clear message when the database does not match the
    migrations. The packaged program applies new ones itself, because its users
    have no command line, and keeps a copy of the data from before.
    """

    HELP = "https://plumbline.markosterk.com/guide/install/#use-an-older-version"
    #: Why the start was stopped. desktop_main.py shows it to the user.
    problem: ClassVar[str] = ""

    def init(self) -> None:
        self.app.add_on_startup_method(self.check)

    async def check(self) -> None:
        migrations: Migrate = self.app.extensions[Collection.db_name()].migrations  # ty: ignore[unresolved-attribute]
        status = await migrations.status()
        if status.pending and not status.problems and getattr(sys, "frozen", False):
            if status.current_version:
                await asyncio.to_thread(
                    DatabaseCopy.make, self.file(migrations), status.current_version
                )
            await migrations._cli_controller.migrate()
            status = await migrations.status()
        if status.pending or status.problems:
            SchemaGuard.problem = self.explain(migrations, status)
            raise RuntimeError(SchemaGuard.problem)

    def file(self, migrations: Migrate) -> Path:
        return Path(migrations.pyway_settings()["database_name"])

    def explain(self, migrations: Migrate, status: MigrationsStatus) -> str:
        if any(m.state is MigrationState.MISSING_FILE for m in status.problems):
            return self.explain_newer(self.file(migrations), status)
        names = ", ".join(m.name for m in (*status.pending, *status.problems))
        return (
            f"The database schema does not match the migrations ({names}). "
            "Run: uv run patera cli migrate:migrate"
        )

    def explain_newer(self, database: Path, status: MigrationsStatus) -> str:
        text = (
            "Your data was last used by a newer version of Plumbline, and this version "
            "cannot read it. Nothing was changed.\n\n"
            "Install the newer version again to continue with your data."
        )
        known = [m.version for m in status.migrations if m.state is MigrationState.APPLIED]
        copy = DatabaseCopy.path(database, str(known[-1])) if known else None
        if copy and copy.is_file():
            text += (
                f"\n\nTo use this version, continue with the copy from before the update:\n{copy}"
            )
        return f"{text}\n\nMore about this: {self.HELP}"
