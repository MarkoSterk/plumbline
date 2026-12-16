import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from patera import Service
from patera.injectable import Inject

from app.databases import Databases
from app.domain.environment_node import EnvironmentNode
from app.domain.workspace_node import WorkspaceNode
from app.exceptions.invalid_change import InvalidChange
from app.exceptions.invalid_import import InvalidImport
from app.models import Workspace
from app.repositories.collections_repository import CollectionsRepository
from app.repositories.environments_repository import EnvironmentsRepository
from app.repositories.workspaces_repository import WorkspacesRepository
from app.schemas.shared_workspace import SharedStatus, SharedWorkspaceResponse
from app.schemas.variable import Variable
from app.schemas.workspace import WorkspaceInput
from app.utils.clock import Clock
from app.utils.local_details import LocalDetails
from app.utils.unique_name import UniqueName
from app.utils.workspace_fingerprint import WorkspaceFingerprint
from app.utils.workspace_reader import WorkspaceReader

from .schema_guard import SchemaGuard
from .shared_workspaces_config import SharedWorkspacesConfig
from .transfer_service import TransferService
from .tree_service import TreeService
from .workspaces_service import WorkspacesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class SharedWorkspacesService(Service["App", SharedWorkspacesConfig]):
    """
    Keeps workspaces up to date with files, such as ones committed to a
    repository. A changed file replaces the contents of its workspace; changes
    made here in the meantime are kept in a copy.
    """

    # Created first, so that the database is connected and its schema checked
    # before the files are read at the start.
    databases: Inject[Databases]
    guard: Inject[SchemaGuard]
    workspaces: Inject[WorkspacesService]
    rows: Inject[WorkspacesRepository]
    collections: Inject[CollectionsRepository]
    environments: Inject[EnvironmentsRepository]
    transfer: Inject[TransferService]
    tree: Inject[TreeService]

    def init(self) -> None:
        #: The latest outcome for every file.
        self._outcomes: dict[str, SharedWorkspaceResponse] = {}
        self.app.add_on_startup_method(self.start)

    async def start(self) -> None:
        if self.configs.FILES:
            await self.refresh_all()

    def outcomes(self) -> list[SharedWorkspaceResponse]:
        return list(self._outcomes.values())

    async def refresh_all(self) -> list[SharedWorkspaceResponse]:
        """Reads every file. One that cannot be read changes nothing."""
        database = self.app.extensions[Workspace.db_name()]
        for file in dict.fromkeys(self.configs.FILES):
            try:
                async with database.session_scope():
                    outcome = await self._refresh(file)
            except InvalidImport as error:
                async with database.session_scope():
                    workspace = await self.rows.of_file(file)
                outcome = self._outcome(
                    file, SharedStatus.FAILED, workspace, message=str(error)
                )
                self.app.logger.warning(f"Shared workspace {file}: {error}")
            self._outcomes[file] = outcome
        return self.outcomes()

    async def save(self, workspace_id: int) -> SharedWorkspaceResponse:
        """Writes the workspace to its file, unless that has changed meanwhile."""
        workspace = await self.workspaces.get(workspace_id)
        file = workspace.shared_file
        if file is None or file not in self.configs.FILES:
            raise InvalidChange("This workspace has no shared file.")
        path = Path(file)
        if path.exists():
            try:
                found, _ = self._read(file)
            except InvalidImport as error:
                raise InvalidChange(f"{file} was not replaced. {error}") from None
            if WorkspaceFingerprint.of(found, True) != workspace.shared_digest:
                raise InvalidChange(
                    f"{file} has changed since it was loaded. Load the shared files "
                    "again first; your changes are then kept in a copy."
                )
        content = await self.transfer.export_workspaces([workspace], False)
        draft = path.with_name(f"{path.name}.tmp")
        try:
            draft.write_text(
                self.transfer.as_text(content), encoding="utf-8", newline="\n"
            )
            os.replace(draft, path)
        except OSError as error:
            draft.unlink(missing_ok=True)
            raise InvalidChange(f"{file} cannot be written: {error}") from None
        written, _ = self._read(file)
        await self._remember(workspace, WorkspaceFingerprint.of(written, True))
        self._outcomes[file] = self._outcome(file, SharedStatus.SAVED, workspace)
        return self._outcomes[file]

    @staticmethod
    def _read(file: str) -> tuple[WorkspaceNode, list[str]]:
        try:
            text = Path(file).read_text(encoding="utf-8-sig")
        except FileNotFoundError:
            raise InvalidImport("There is no such file.") from None
        except (OSError, UnicodeDecodeError) as error:
            raise InvalidImport(f"The file cannot be read: {error}") from None
        return WorkspaceReader.read(text)

    async def _refresh(self, file: str) -> SharedWorkspaceResponse:
        node, warnings = self._read(file)
        digest = WorkspaceFingerprint.of(node, True)
        workspace = await self.rows.of_file(file)
        if workspace is None:
            workspace = await self._same_contents(node)
            if workspace is not None:
                workspace.shared_file = file
                await self._remember(workspace, digest)
                return self._outcome(file, SharedStatus.CURRENT, workspace)
            workspace = await self._add(node.name)
            workspace.shared_file = file
        elif workspace.shared_digest == digest:
            return self._outcome(file, SharedStatus.CURRENT, workspace)

        local = await self._load(workspace)
        copy_name = ""
        # Nothing to keep when the changes made here are what the file has now.
        unchanged = (workspace.shared_state, WorkspaceFingerprint.of(node))
        if workspace.shared_state and WorkspaceFingerprint.of(local) not in unchanged:
            copy = await self._add(f"{workspace.name[:180]} (my changes)")
            await self._replace(copy, local)
            copy_name = copy.name
        LocalDetails.keep(node, local, warnings)
        for collection in node.collections:
            await self.transfer.drop_unknown_files(collection.children, warnings)
        await self._replace(workspace, node)
        await self._remember(workspace, digest)
        return self._outcome(
            file,
            SharedStatus.LOADED,
            workspace,
            copy_name=copy_name,
            warnings=warnings,
        )

    async def _same_contents(self, node: WorkspaceNode) -> Workspace | None:
        """The workspace the file was exported from, if it is on this computer."""
        wanted = WorkspaceFingerprint.of(node)
        for workspace in await self.workspaces.all():
            if workspace.shared_file is None and wanted == WorkspaceFingerprint.of(
                await self._load(workspace)
            ):
                return workspace
        return None

    async def _add(self, name: str) -> Workspace:
        taken = {workspace.name for workspace in await self.workspaces.all()}
        name = UniqueName.among(name, taken)
        return await self.workspaces.create(WorkspaceInput(name=name))

    async def _remember(self, workspace: Workspace, digest: str) -> None:
        """Notes that the workspace and its file agree now."""
        workspace.shared_digest = digest
        workspace.shared_state = WorkspaceFingerprint.of(await self._load(workspace))
        await self.rows.flush()

    async def _load(self, workspace: Workspace) -> WorkspaceNode:
        globals_, *environments = await self.environments.ordered(workspace.id)
        return WorkspaceNode(
            name=workspace.name,
            collections=[
                await self.tree.load(item)
                for item in await self.collections.ordered(workspace.id)
            ],
            environments=[
                EnvironmentNode(item.name, self._variables(item.variables))
                for item in environments
            ],
            globals=self._variables(globals_.variables),
        )

    @staticmethod
    def _variables(rows: list[dict[str, Any]]) -> list[Variable]:
        return [Variable.model_validate(row) for row in rows]

    async def _replace(self, workspace: Workspace, node: WorkspaceNode) -> None:
        """
        Gives the workspace other contents. What has the same name stays the
        same item, so that open tabs, history and the chosen environment fit.
        """
        await self.tree.replace(workspace.id, node.collections)
        globals_, *known = await self.environments.ordered(workspace.id)
        globals_.variables = [row.model_dump(mode="json") for row in node.globals]
        for item in node.environments:
            variables = [row.model_dump(mode="json") for row in item.variables]
            found = next((row for row in known if row.name == item.name), None)
            if found is not None:
                known.remove(found)
                found.variables = variables
            else:
                await self.environments.create_and_flush(
                    workspace_id=workspace.id,
                    name=item.name,
                    is_global=False,
                    variables=variables,
                )
        for environment in known:
            await self.environments.delete(environment)
        await self.environments.flush()

    @staticmethod
    def _outcome(
        file: str,
        status: SharedStatus,
        workspace: Workspace | None = None,
        message: str = "",
        copy_name: str = "",
        warnings: list[str] | None = None,
    ) -> SharedWorkspaceResponse:
        return SharedWorkspaceResponse(
            file=file,
            status=status,
            workspace_id=workspace.id if workspace else None,
            name=workspace.name if workspace else "",
            message=message,
            copy_name=copy_name,
            warnings=warnings or [],
            checked_at=Clock.now_ms(),
        )
