from typing import TYPE_CHECKING

from patera.database.sql import Repository

from app.models import Collection

if TYPE_CHECKING:
    from app import App  # noqa: F401


class CollectionsRepository(Repository[Collection, "App"]):
    model = Collection

    async def ordered(self, workspace_id: int) -> list[Collection]:
        return (
            await self.query.filter_by(workspace_id=workspace_id)
            .order_by(Collection.position, Collection.id)
            .all()
        )
