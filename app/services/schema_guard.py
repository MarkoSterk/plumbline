import sys
from typing import TYPE_CHECKING

from patera import Service

from app.models import Collection

if TYPE_CHECKING:
    from app import App  # noqa: F401


class SchemaGuard(Service["App"]):
    """
    Stops the start with a clear message when migrations were not applied.
    The packaged program applies them itself: its users have no command line.
    """

    def init(self) -> None:
        self.app.add_on_startup_method(self.check)

    async def check(self) -> None:
        database = self.app.extensions[Collection.db_name()]
        status = await database.migrations.status()  # ty: ignore[missing-attribute]
        if status.pending and not status.problems and getattr(sys, "frozen", False):
            await database.migrations._cli_controller.migrate()
            status = await database.migrations.status()
        if status.pending or status.problems:
            names = ", ".join(m.name for m in (*status.pending, *status.problems))
            raise RuntimeError(
                f"The database schema does not match the migrations ({names}). "
                "Run: uv run patera cli migrate:migrate"
            )
