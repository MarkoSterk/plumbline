from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.exceptions.invalid_change import InvalidChange
from app.exceptions.missing_item import MissingItem
from app.models import Folder
from app.repositories.folders_repository import FoldersRepository
from app.schemas.folder import FolderInput

from .tree_service import TreeService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class FoldersService(Service["App"]):
    folders: Inject[FoldersRepository]
    tree: Inject[TreeService]

    async def get(self, folder_id: int) -> Folder:
        folder = await self.folders.get(folder_id)
        if folder is None:
            raise MissingItem("folder", folder_id)
        return folder

    async def create(self, data: FolderInput) -> Folder:
        await self.tree.check_place(data.collection_id, data.parent_id)
        return await self.folders.create_and_flush(
            **data.model_dump(mode="json"),
            position=await self.tree.next_position(data.collection_id, data.parent_id),
        )

    async def update(self, folder_id: int, data: FolderInput) -> Folder:
        folder = await self.get(folder_id)
        if (folder.collection_id, folder.parent_id) != (
            data.collection_id,
            data.parent_id,
        ):
            raise InvalidChange("Folders are moved with /api/tree/move.")
        folder.name = data.name
        folder.description = data.description
        folder.auth = data.auth.model_dump(mode="json")
        await self.folders.flush()
        return folder

    async def delete(self, folder_id: int) -> None:
        await self.folders.delete(await self.get(folder_id))
        await self.folders.flush()
