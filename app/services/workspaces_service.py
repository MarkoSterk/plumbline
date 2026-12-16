from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.exceptions.invalid_change import InvalidChange
from app.exceptions.missing_item import MissingItem
from app.models import Workspace
from app.repositories.collections_repository import CollectionsRepository
from app.repositories.environments_repository import EnvironmentsRepository
from app.repositories.folders_repository import FoldersRepository
from app.repositories.requests_repository import RequestsRepository
from app.repositories.workspaces_repository import WorkspacesRepository
from app.schemas.collection import CollectionResponse
from app.schemas.environment import EnvironmentResponse
from app.schemas.folder import FolderResponse
from app.schemas.saved_request import SavedRequestSummary
from app.schemas.workspace import WorkspaceContents, WorkspaceInput
from app.utils.clock import Clock

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkspacesService(Service["App"]):
    workspaces: Inject[WorkspacesRepository]
    collections: Inject[CollectionsRepository]
    folders: Inject[FoldersRepository]
    requests: Inject[RequestsRepository]
    environments: Inject[EnvironmentsRepository]

    async def get(self, workspace_id: int) -> Workspace:
        workspace = await self.workspaces.get(workspace_id)
        if workspace is None:
            raise MissingItem("workspace", workspace_id)
        return workspace

    async def all(self) -> list[Workspace]:
        return await self.workspaces.ordered()

    async def create(self, data: WorkspaceInput) -> Workspace:
        """Adds a workspace with its own, empty globals."""
        workspace = await self.workspaces.create_and_flush(
            name=data.name, created_at=Clock.now_ms()
        )
        await self.environments.create_and_flush(
            workspace_id=workspace.id, name="Globals", is_global=True, variables=[]
        )
        return workspace

    async def update(self, workspace_id: int, data: WorkspaceInput) -> Workspace:
        workspace = await self.get(workspace_id)
        workspace.name = data.name
        await self.workspaces.flush()
        return workspace

    async def delete(self, workspace_id: int) -> None:
        """Deletes the workspace with everything in it."""
        workspace = await self.get(workspace_id)
        if len(await self.all()) == 1:
            raise InvalidChange("The only workspace cannot be deleted.")
        await self.workspaces.delete(workspace)
        await self.workspaces.flush()

    async def contents(self, workspace_id: int) -> WorkspaceContents:
        workspace = await self.get(workspace_id)
        return WorkspaceContents(
            id=workspace.id,
            name=workspace.name,
            collections=[
                CollectionResponse.model_validate(item)
                for item in await self.collections.ordered(workspace_id)
            ],
            folders=[
                FolderResponse.model_validate(item)
                for item in await self.folders.ordered(workspace_id)
            ],
            requests=[
                SavedRequestSummary.model_validate(item)
                for item in await self.requests.ordered(workspace_id)
            ],
            environments=[
                EnvironmentResponse.model_validate(item)
                for item in await self.environments.ordered(workspace_id)
            ],
        )
