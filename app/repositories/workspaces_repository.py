from typing import TYPE_CHECKING

from patera.database.sql import Repository
from sqlalchemy import func, update

from app.models import Workspace

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkspacesRepository(Repository[Workspace, "App"]):
    model = Workspace

    async def ordered(self) -> list[Workspace]:
        return await self.query.order_by(func.lower(Workspace.name), Workspace.id).all()

    async def of_file(self, file: str) -> Workspace | None:
        return await self.query.filter_by(shared_file=file).first()

    async def lock(self, workspace_id: int) -> None:
        """
        Makes other writers wait until this transaction ends, so that what is
        read from now on cannot change before it is written back. SQLite locks
        with the first write, which is why this one changes nothing.
        """
        await self.session.execute(
            update(Workspace)
            .where(Workspace.id == workspace_id)
            .values(name=Workspace.name)
            .execution_options(synchronize_session=False)
        )
