from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.domain.collection_node import CollectionNode
from app.domain.folder_node import FolderNode
from app.domain.request_node import RequestNode
from app.exceptions.invalid_change import InvalidChange
from app.exceptions.missing_item import MissingItem
from app.models import Collection, Folder, SavedRequest
from app.repositories.collections_repository import CollectionsRepository
from app.repositories.folders_repository import FoldersRepository
from app.repositories.requests_repository import RequestsRepository
from app.schemas.draft import AuthConfig, RequestDraft
from app.schemas.tree import TreeItem, TreeItemKind, TreeMove
from app.schemas.variable import Variable
from app.utils.clock import Clock

if TYPE_CHECKING:
    from app import App  # noqa: F401


class TreeService(Service["App"]):
    """
    The order and nesting of collections. Folders and requests next to each
    other share one sequence of positions, so they can be mixed.
    """

    collections: Inject[CollectionsRepository]
    folders: Inject[FoldersRepository]
    requests: Inject[RequestsRepository]

    async def check_place(self, collection_id: int, folder_id: int | None) -> None:
        """Raises unless the folder, if any, is in the collection."""
        if await self.collections.get(collection_id) is None:
            raise MissingItem("collection", collection_id)
        if folder_id is None:
            return
        folder = await self.folders.get(folder_id)
        if folder is None:
            raise MissingItem("folder", folder_id)
        if folder.collection_id != collection_id:
            raise InvalidChange("The folder belongs to another collection.")

    async def children(
        self, collection_id: int, folder_id: int | None
    ) -> list[Folder | SavedRequest]:
        found: list[Folder | SavedRequest] = [
            *await self.folders.siblings(collection_id, folder_id),
            *await self.requests.siblings(collection_id, folder_id),
        ]
        return sorted(found, key=TreeService.order)

    @staticmethod
    def order(item: Folder | SavedRequest) -> tuple[int, bool, int]:
        return item.position, isinstance(item, SavedRequest), item.id

    async def next_position(self, collection_id: int, folder_id: int | None) -> int:
        siblings = await self.children(collection_id, folder_id)
        return siblings[-1].position + 1 if siblings else 0

    async def move(self, move: TreeMove) -> None:
        item = await self.find(move.item)
        await self.check_place(move.collection_id, move.folder_id)
        if isinstance(item, Folder):
            await self._check_not_inside(item, move.folder_id)
            if item.collection_id != move.collection_id:
                await self._change_collection(item, move.collection_id)
            item.parent_id = move.folder_id
        else:
            item.collection_id = move.collection_id
            item.folder_id = move.folder_id

        siblings = [
            sibling
            for sibling in await self.children(move.collection_id, move.folder_id)
            if sibling is not item
        ]
        before = await self.find(move.before) if move.before else None
        index = siblings.index(before) if before in siblings else len(siblings)
        siblings.insert(index, item)
        for position, sibling in enumerate(siblings):
            sibling.position = position
        await self.requests.flush()

    async def find(self, item: TreeItem) -> Folder | SavedRequest:
        repository = self.folders if item.kind is TreeItemKind.FOLDER else self.requests
        found = await repository.get(item.id)
        if found is None:
            raise MissingItem(item.kind.value, item.id)
        return found

    async def _check_not_inside(self, folder: Folder, target_id: int | None) -> None:
        while target_id is not None:
            if target_id == folder.id:
                raise InvalidChange("A folder cannot be moved into itself.")
            target = await self.folders.get(target_id)
            target_id = target.parent_id if target else None

    async def _change_collection(self, folder: Folder, collection_id: int) -> None:
        for child in await self.children(folder.collection_id, folder.id):
            if isinstance(child, Folder):
                await self._change_collection(child, collection_id)
            else:
                child.collection_id = collection_id
        folder.collection_id = collection_id

    async def load(self, collection: Collection) -> CollectionNode:
        """The collection with everything in it."""
        return CollectionNode(
            name=collection.name,
            description=collection.description,
            auth=AuthConfig.model_validate(collection.auth),
            variables=[Variable.model_validate(row) for row in collection.variables],
            children=await self._load_children(collection.id, None),
        )

    async def _load_children(
        self, collection_id: int, folder_id: int | None
    ) -> list[FolderNode | RequestNode]:
        nodes: list[FolderNode | RequestNode] = []
        for child in await self.children(collection_id, folder_id):
            if isinstance(child, Folder):
                nodes.append(
                    FolderNode(
                        name=child.name,
                        description=child.description,
                        auth=AuthConfig.model_validate(child.auth),
                        children=await self._load_children(collection_id, child.id),
                    )
                )
            else:
                nodes.append(
                    RequestNode(child.name, RequestDraft.model_validate(child.draft))
                )
        return nodes

    async def next_collection_position(self, workspace_id: int) -> int:
        ordered = await self.collections.ordered(workspace_id)
        return ordered[-1].position + 1 if ordered else 0

    async def store(self, node: CollectionNode, workspace_id: int) -> Collection:
        """Adds the collection, with everything in it, as a new one."""
        collection = await self.collections.create_and_flush(
            workspace_id=workspace_id,
            name=node.name,
            description=node.description,
            auth=node.auth.model_dump(mode="json"),
            variables=[row.model_dump(mode="json") for row in node.variables],
            position=await self.next_collection_position(workspace_id),
            created_at=Clock.now_ms(),
        )
        await self._store_children(collection.id, None, node.children)
        return collection

    async def _store_children(
        self,
        collection_id: int,
        folder_id: int | None,
        nodes: list[FolderNode | RequestNode],
    ) -> None:
        for position, node in enumerate(nodes):
            if isinstance(node, FolderNode):
                folder = await self.folders.create_and_flush(
                    collection_id=collection_id,
                    parent_id=folder_id,
                    name=node.name,
                    description=node.description,
                    auth=node.auth.model_dump(mode="json"),
                    position=position,
                )
                await self._store_children(collection_id, folder.id, node.children)
            else:
                self.requests.create(
                    collection_id=collection_id,
                    folder_id=folder_id,
                    name=node.name,
                    method=node.draft.method,
                    url=node.draft.url,
                    draft=node.draft.model_dump(mode="json"),
                    position=position,
                    updated_at=Clock.now_ms(),
                )
        await self.requests.flush()

    async def replace(self, workspace_id: int, nodes: list[CollectionNode]) -> None:
        """Gives a workspace these collections; those with a known name stay."""
        known = await self.collections.ordered(workspace_id)
        for position, node in enumerate(nodes):
            collection = next((row for row in known if row.name == node.name), None)
            if collection is None:
                collection = await self.store(node, workspace_id)
            else:
                known.remove(collection)
                collection.description = node.description
                collection.auth = node.auth.model_dump(mode="json")
                collection.variables = [
                    row.model_dump(mode="json") for row in node.variables
                ]
                await self._replace_children(collection.id, None, node.children)
            collection.position = position
        for collection in known:
            await self.collections.delete(collection)
        await self.collections.flush()

    async def _replace_children(
        self,
        collection_id: int,
        folder_id: int | None,
        nodes: list[FolderNode | RequestNode],
    ) -> None:
        known = await self.children(collection_id, folder_id)
        for position, node in enumerate(nodes):
            kind = Folder if isinstance(node, FolderNode) else SavedRequest
            item = next(
                (row for row in known if type(row) is kind and row.name == node.name),
                None,
            )
            if item is not None:
                known.remove(item)
            if isinstance(node, FolderNode):
                auth = node.auth.model_dump(mode="json")
                if not isinstance(item, Folder):
                    item = await self.folders.create_and_flush(
                        collection_id=collection_id,
                        parent_id=folder_id,
                        name=node.name,
                        auth=auth,
                    )
                item.description = node.description
                item.auth = auth
                await self._replace_children(collection_id, item.id, node.children)
            else:
                draft = node.draft.model_dump(mode="json")
                if not isinstance(item, SavedRequest):
                    item = await self.requests.create_and_flush(
                        collection_id=collection_id,
                        folder_id=folder_id,
                        name=node.name,
                        method=node.draft.method,
                        draft=draft,
                        updated_at=Clock.now_ms(),
                    )
                elif item.draft != draft:
                    item.updated_at = Clock.now_ms()
                item.method = node.draft.method
                item.url = node.draft.url
                item.draft = draft
            item.position = position
        for item in known:
            if isinstance(item, Folder):
                await self.folders.delete(item)
            else:
                await self.requests.delete(item)
        await self.requests.flush()
