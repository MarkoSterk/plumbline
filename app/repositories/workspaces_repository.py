from typing import TYPE_CHECKING

from patera.database.sql import Repository
from sqlalchemy import func

from app.models import Workspace

if TYPE_CHECKING:
    from app import App


class WorkspacesRepository(Repository[Workspace, "App"]):
    model = Workspace

    async def ordered(self) -> list[Workspace]:
        return await self.query.order_by(func.lower(Workspace.name), Workspace.id).all()
