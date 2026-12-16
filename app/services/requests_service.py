from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.exceptions.missing_item import MissingItem
from app.models import SavedRequest
from app.repositories.requests_repository import RequestsRepository
from app.schemas.draft import RequestDraft
from app.schemas.saved_request import SavedRequestInput
from app.schemas.tree import TreeItem, TreeItemKind, TreeMove
from app.utils.clock import Clock
from app.utils.unique_name import UniqueName

from .tree_service import TreeService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class RequestsService(Service["App"]):
    requests: Inject[RequestsRepository]
    tree: Inject[TreeService]

    async def get(self, request_id: int) -> SavedRequest:
        request = await self.requests.get(request_id)
        if request is None:
            raise MissingItem("request", request_id)
        return request

    async def create(self, data: SavedRequestInput) -> SavedRequest:
        await self.tree.check_place(data.collection_id, data.folder_id)
        return await self.requests.create_and_flush(
            collection_id=data.collection_id,
            folder_id=data.folder_id,
            name=data.name,
            method=data.draft.method,
            url=data.draft.url,
            draft=data.draft.model_dump(mode="json"),
            position=await self.tree.next_position(data.collection_id, data.folder_id),
            updated_at=Clock.now_ms(),
        )

    async def update(self, request_id: int, data: SavedRequestInput) -> SavedRequest:
        """Saves name and draft; a changed place moves the request to its end."""
        request = await self.get(request_id)
        if (request.collection_id, request.folder_id) != (
            data.collection_id,
            data.folder_id,
        ):
            await self.tree.move(
                TreeMove(
                    item=TreeItem(kind=TreeItemKind.REQUEST, id=request_id),
                    collection_id=data.collection_id,
                    folder_id=data.folder_id,
                )
            )
        request.name = data.name
        request.method = data.draft.method
        request.url = data.draft.url
        request.draft = data.draft.model_dump(mode="json")
        request.updated_at = Clock.now_ms()
        await self.requests.flush()
        return request

    async def duplicate(self, request_id: int) -> SavedRequest:
        request = await self.get(request_id)
        return await self.create(
            SavedRequestInput(
                collection_id=request.collection_id,
                folder_id=request.folder_id,
                name=UniqueName.copy_of(request.name),
                draft=RequestDraft.model_validate(request.draft),
            )
        )

    async def delete(self, request_id: int) -> None:
        await self.requests.delete(await self.get(request_id))
        await self.requests.flush()
