from typing import TYPE_CHECKING

from patera.database.sql import Repository
from sqlalchemy import select

from app.models import Collection, Folder

if TYPE_CHECKING:
    from app import App  # noqa: F401


class FoldersRepository(Repository[Folder, "App"]):
    model = Folder

    async def ordered(self, workspace_id: int) -> list[Folder]:
        collections = select(Collection.id).where(
            Collection.workspace_id == workspace_id
        )
        return (
            await self.query.where(Folder.collection_id.in_(collections))
            .order_by(Folder.position, Folder.id)
            .all()
        )

    async def siblings(self, collection_id: int, folder_id: int | None) -> list[Folder]:
        return await self.query.where(
            Folder.collection_id == collection_id,
            Folder.parent_id.is_(None)
            if folder_id is None
            else Folder.parent_id == folder_id,
        ).all()
