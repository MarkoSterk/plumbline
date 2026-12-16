from typing import TYPE_CHECKING

from patera.database.sql import Repository
from sqlalchemy import select

from app.models import Collection, SavedRequest

if TYPE_CHECKING:
    from app import App  # noqa: F401


class RequestsRepository(Repository[SavedRequest, "App"]):
    model = SavedRequest

    async def ordered(self, workspace_id: int) -> list[SavedRequest]:
        collections = select(Collection.id).where(
            Collection.workspace_id == workspace_id
        )
        return (
            await self.query.where(SavedRequest.collection_id.in_(collections))
            .order_by(SavedRequest.position, SavedRequest.id)
            .all()
        )

    async def siblings(
        self, collection_id: int, folder_id: int | None
    ) -> list[SavedRequest]:
        return await self.query.where(
            SavedRequest.collection_id == collection_id,
            SavedRequest.folder_id.is_(None)
            if folder_id is None
            else SavedRequest.folder_id == folder_id,
        ).all()
