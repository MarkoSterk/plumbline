from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.domain.collection_node import CollectionNode
from app.exceptions.missing_item import MissingItem
from app.models import Collection
from app.repositories.collections_repository import CollectionsRepository
from app.schemas.collection import CollectionInput
from app.utils.unique_name import UniqueName

from .tree_service import TreeService
from .workspaces_service import WorkspacesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class CollectionsService(Service["App"]):
    collections: Inject[CollectionsRepository]
    tree: Inject[TreeService]
    workspaces: Inject[WorkspacesService]

    async def get(self, collection_id: int) -> Collection:
        collection = await self.collections.get(collection_id)
        if collection is None:
            raise MissingItem("collection", collection_id)
        return collection

    async def create(self, data: CollectionInput) -> Collection:
        await self.workspaces.get(data.workspace_id)
        return await self.tree.store(
            CollectionNode(
                name=data.name,
                description=data.description,
                auth=data.auth,
                variables=data.variables,
            ),
            data.workspace_id,
        )

    async def update(self, collection_id: int, data: CollectionInput) -> Collection:
        """Saves the settings; another workspace takes the collection there."""
        collection = await self.get(collection_id)
        if collection.workspace_id != data.workspace_id:
            await self.workspaces.get(data.workspace_id)
            collection.position = await self.tree.next_collection_position(
                data.workspace_id
            )
        for name, value in data.model_dump(mode="json").items():
            setattr(collection, name, value)
        await self.collections.flush()
        return collection

    async def duplicate(self, collection_id: int) -> Collection:
        collection = await self.get(collection_id)
        node = await self.tree.load(collection)
        node.name = UniqueName.copy_of(node.name)
        return await self.tree.store(node, collection.workspace_id)

    async def delete(self, collection_id: int) -> None:
        await self.collections.delete(await self.get(collection_id))
        await self.collections.flush()
