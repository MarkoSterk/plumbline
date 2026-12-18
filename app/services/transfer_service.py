import json
from typing import TYPE_CHECKING, Any

from patera import Service
from patera.injectable import Inject
from pydantic import ValidationError

from app.domain.folder_node import FolderNode
from app.domain.request_node import RequestNode
from app.exceptions.invalid_import import InvalidImport
from app.models import Collection, Environment, Workspace
from app.repositories.collections_repository import CollectionsRepository
from app.schemas.environment import EnvironmentInput
from app.schemas.transfer import ImportInput, ImportKind, ImportResult
from app.schemas.variable import Variable
from app.schemas.workspace import WorkspaceInput
from app.utils.curl_command import CurlCommand
from app.utils.document_text import DocumentText
from app.utils.local_details import LocalDetails
from app.utils.open_api_reader import OpenApiReader
from app.utils.postman_reader import PostmanReader
from app.utils.postman_writer import PostmanWriter
from app.utils.unique_name import UniqueName
from app.utils.workspace_file import WorkspaceFile

from .document_loader import DocumentLoader
from .environments_service import EnvironmentsService
from .files_service import FilesService
from .tree_service import TreeService
from .workspaces_service import WorkspacesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class TransferService(Service["App"]):
    """Imports and exports collections, environments, workspaces and cURL."""

    collections: Inject[CollectionsRepository]
    documents: Inject[DocumentLoader]
    environments: Inject[EnvironmentsService]
    files: Inject[FilesService]
    tree: Inject[TreeService]
    workspaces: Inject[WorkspacesService]

    async def import_text(self, data: ImportInput) -> ImportResult:
        """Recognizes the content; raises InvalidImport for anything else."""
        if CurlCommand.looks_like(data.content):
            draft, warnings = CurlCommand.parse(data.content)
            return ImportResult(
                kind=ImportKind.REQUEST,
                name="Imported request",
                draft=draft,
                warnings=warnings,
            )
        text, address = data.content, None
        if DocumentLoader.is_address(text):
            text, address = await self.documents.load(text)
        try:
            content, kind = DocumentText.parse(text)
        except ValueError:
            raise InvalidImport(
                f"{address} is not a JSON or YAML file."
                if address
                else "This is neither a cURL command, a URL nor a JSON or YAML file."
            ) from None
        if kind == DocumentText.YAML and not OpenApiReader.is_document(content):
            # Of the files that can be imported, only OpenAPI documents are YAML.
            raise InvalidImport("The YAML is not an OpenAPI document.")
        try:
            if WorkspaceFile.is_workspaces(content):
                return await self._import_workspaces(content)
            await self.workspaces.get(data.workspace_id)
            if OpenApiReader.is_document(content):
                return await self._import_api(content, address, data.workspace_id)
            if PostmanReader.is_collection(content):
                return await self._import_collection(content, data.workspace_id)
            if isinstance(content, dict) and isinstance(content.get("values"), list):
                return await self._import_environment(content, data.workspace_id)
        except ValidationError as error:
            first = error.errors()[0]
            place = ".".join(map(str, first["loc"]))
            raise InvalidImport(
                f"The file has an invalid value at {place}: {first['msg']}"
            ) from None
        raise InvalidImport(
            "The JSON is not an OpenAPI document, a collection (version 2.0 or "
            "2.1), an environment or a Plumbline workspace."
        )

    async def _import_api(
        self, content: dict[str, Any], address: str | None, workspace_id: int
    ) -> ImportResult:
        """Adds a collection for each group of an OpenAPI document."""
        if not OpenApiReader.is_supported(content):
            raise InvalidImport("Only OpenAPI documents of version 3 can be imported.")
        reader = OpenApiReader(content, address)
        nodes = reader.collections()
        if not nodes:
            raise InvalidImport("The OpenAPI document describes no requests.")
        taken = {row.name for row in await self.collections.ordered(workspace_id)}
        for node in nodes:
            if node.name in taken:
                name = f"{node.name[:90]} ({reader.title[:90]})"
                node.name = UniqueName.among(name, taken)
            taken.add(node.name)
            await self.tree.store(node, workspace_id)
        return ImportResult(
            kind=ImportKind.API,
            name=reader.title,
            collections=len(nodes),
            requests=sum(len(node.children) for node in nodes),
            warnings=reader.warnings,
        )

    async def _import_collection(
        self, content: dict[str, Any], workspace_id: int
    ) -> ImportResult:
        node, warnings = PostmanReader.collection(content)
        await self.drop_unknown_files(node.children, warnings)
        self._pause_python_tests(node.children, warnings)
        collection = await self.tree.store(node, workspace_id)
        return ImportResult(
            kind=ImportKind.COLLECTION,
            name=collection.name,
            id=collection.id,
            warnings=warnings,
        )

    async def drop_unknown_files(
        self, nodes: list[FolderNode | RequestNode], warnings: list[str]
    ) -> None:
        """Exports name files of the installation that wrote them."""
        for node in nodes:
            if isinstance(node, FolderNode):
                await self.drop_unknown_files(node.children, warnings)
                continue
            body = node.draft.body
            if body.file and not await self.files.is_kept(body.file):
                body.file = None
                warnings.append(f"Attach the body file of {node.name!r} again.")
            for field in body.form_data:
                kept = [ref for ref in field.files if await self.files.is_kept(ref)]
                if len(kept) < len(field.files):
                    field.files = kept
                    warnings.append(
                        f"Attach the file for {field.key!r} in {node.name!r} again."
                    )

    def _pause_python_tests(
        self, nodes: list[FolderNode | RequestNode], warnings: list[str]
    ) -> None:
        for node in nodes:
            if isinstance(node, FolderNode):
                self._pause_python_tests(node.children, warnings)
            else:
                LocalDetails.pause_python(node, warnings)

    async def _import_environment(
        self, content: dict[str, Any], workspace_id: int
    ) -> ImportResult:
        variables = PostmanReader.variables(content["values"])
        environment = await self.environments.create(
            EnvironmentInput(
                workspace_id=workspace_id,
                name=PostmanReader.name(content.get("name"), "Imported environment"),
                variables=variables,
            )
        )
        return ImportResult(
            kind=ImportKind.ENVIRONMENT, name=environment.name, id=environment.id
        )

    async def _import_workspaces(self, content: dict[str, Any]) -> ImportResult:
        """Adds each workspace of the file as a new one; nothing is replaced."""
        if not WorkspaceFile.is_supported(content):
            raise InvalidImport("The file was written by a newer Plumbline.")
        rows = PostmanReader.rows(content.get("workspaces"))
        if not rows:
            raise InvalidImport("The file has no workspaces.")
        taken = {workspace.name for workspace in await self.workspaces.all()}
        added: list[Workspace] = []
        warnings: list[str] = []
        for row in rows:
            name = PostmanReader.name(row.get("name"), "Imported workspace")
            name = UniqueName.among(name, taken)
            taken.add(name)
            workspace = await self.workspaces.create(WorkspaceInput(name=name))
            added.append(workspace)
            await self._fill_workspace(workspace, row, warnings)
        return ImportResult(
            kind=ImportKind.WORKSPACE,
            name=", ".join(workspace.name for workspace in added),
            id=added[0].id,
            warnings=warnings,
        )

    async def _fill_workspace(
        self, workspace: Workspace, row: dict[str, Any], warnings: list[str]
    ) -> None:
        for collection in PostmanReader.rows(row.get("collections")):
            if not PostmanReader.is_collection(collection):
                raise InvalidImport(f"A collection of {workspace.name!r} is invalid.")
            result = await self._import_collection(collection, workspace.id)
            warnings.extend(result.warnings)
        for environment in PostmanReader.rows(row.get("environments")):
            await self._import_environment(environment, workspace.id)
        variables = PostmanReader.variables(row.get("globals"))
        await self.environments.set_globals(workspace.id, variables)

    @staticmethod
    def as_text(content: dict[str, Any]) -> str:
        """JSON with one value per line, so that version control shows changes."""
        return json.dumps(content, indent=2, ensure_ascii=False) + "\n"

    async def export_workspaces(
        self, workspaces: list[Workspace], include_secrets: bool
    ) -> dict[str, Any]:
        return WorkspaceFile.build(
            [await self._workspace(item, include_secrets) for item in workspaces]
        )

    async def _workspace(
        self, workspace: Workspace, include_secrets: bool
    ) -> dict[str, Any]:
        collections = await self.collections.ordered(workspace.id)
        globals_, *environments = await self.environments.ordered(workspace.id)
        return {
            "name": workspace.name,
            "collections": [
                await self.export_collection(item, include_secrets)
                for item in collections
            ],
            "environments": [
                self.export_environment(item, include_secrets) for item in environments
            ],
            "globals": self.export_environment(globals_, include_secrets)["values"],
        }

    async def export_collection(
        self, collection: Collection, include_secrets: bool = False
    ) -> dict[str, Any]:
        node = await self.tree.load(collection)
        return PostmanWriter.collection(node, include_secrets)

    def export_environment(
        self, environment: Environment, include_secrets: bool = False
    ) -> dict[str, Any]:
        return PostmanWriter.environment(
            environment.name,
            [Variable.model_validate(row) for row in environment.variables],
            include_secrets,
        )
