from typing import TYPE_CHECKING

from patera.database.sql import Repository

from app.models import Environment

if TYPE_CHECKING:
    from app import App  # noqa: F401


class EnvironmentsRepository(Repository[Environment, "App"]):
    model = Environment

    async def ordered(self, workspace_id: int) -> list[Environment]:
        """The globals first, then the environments."""
        return (
            await self.query.filter_by(workspace_id=workspace_id)
            .order_by(Environment.is_global.desc(), Environment.id)
            .all()
        )

    async def global_environment(self, workspace_id: int) -> Environment | None:
        return await self.query.filter_by(
            workspace_id=workspace_id, is_global=True
        ).first()
