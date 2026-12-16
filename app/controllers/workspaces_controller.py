from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    QueryParams,
    RequestBody,
    consumes,
    delete,
    get,
    open_api_docs,
    path,
    post,
    produces,
    put,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.transfer import ExportQuery
from app.schemas.workspace import (
    WorkspaceContents,
    WorkspaceInput,
    WorkspaceResponse,
)
from app.services.transfer_service import TransferService
from app.services.workspaces_service import WorkspacesService
from app.utils.download_name import DownloadName

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/workspaces")
class WorkspacesController(Controller["App"]):
    workspaces: Inject[WorkspacesService]
    transfer: Inject[TransferService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def index(self, req: Request) -> Response[list[WorkspaceResponse]]:
        workspaces = await self.workspaces.all()
        return req.res.json(
            [WorkspaceResponse.model_validate(item) for item in workspaces]
        )

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid workspace"),
    )
    async def create(
        self, req: Request, data: RequestBody[WorkspaceInput]
    ) -> Response[WorkspaceResponse]:
        workspace = await self.workspaces.create(data)
        return req.res.json(WorkspaceResponse.model_validate(workspace))

    @get("/export")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def export_all(
        self, req: Request, query: QueryParams[ExportQuery]
    ) -> Response:
        """One file with every workspace."""
        content = await self.transfer.export_workspaces(
            await self.workspaces.all(), query.include_secrets
        )
        disposition = DownloadName.disposition("All workspaces", ".plumbline.json")
        return req.res.json(content).set_header("Content-Disposition", disposition)

    @get("/<int:workspace_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def read(
        self, req: Request, workspace_id: int
    ) -> Response[WorkspaceContents]:
        """Collections, folders, request summaries and environments."""
        return req.res.json(await self.workspaces.contents(workspace_id))

    @put("/<int:workspace_id>")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid workspace"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def update(
        self, req: Request, workspace_id: int, data: RequestBody[WorkspaceInput]
    ) -> Response[WorkspaceResponse]:
        workspace = await self.workspaces.update(workspace_id, data)
        return req.res.json(WorkspaceResponse.model_validate(workspace))

    @delete("/<int:workspace_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
        Descriptor(HttpStatus.CONFLICT, "The only workspace cannot be deleted"),
    )
    async def remove(self, req: Request, workspace_id: int) -> Response:
        """Deletes the workspace with everything in it."""
        await self.workspaces.delete(workspace_id)
        return req.res.no_content()

    @get("/<int:workspace_id>/export")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def export(
        self, req: Request, workspace_id: int, query: QueryParams[ExportQuery]
    ) -> Response:
        """One file with every collection, request and environment."""
        workspace = await self.workspaces.get(workspace_id)
        content = await self.transfer.export_workspaces(
            [workspace], query.include_secrets
        )
        disposition = DownloadName.disposition(workspace.name, ".plumbline.json")
        return req.res.json(content).set_header("Content-Disposition", disposition)
