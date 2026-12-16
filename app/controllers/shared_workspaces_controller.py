from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    get,
    open_api_docs,
    path,
    post,
    produces,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.shared_workspace import SharedWorkspaceResponse
from app.services.shared_workspaces_service import SharedWorkspacesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/shared-workspaces")
class SharedWorkspacesController(Controller["App"]):
    shared: Inject[SharedWorkspacesService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def index(self, req: Request) -> Response[list[SharedWorkspaceResponse]]:
        """The shared files and what happened when they were last read."""
        return req.res.json(self.shared.outcomes())

    @post("/refresh")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def refresh(self, req: Request) -> Response[list[SharedWorkspaceResponse]]:
        """Reads the shared files again, as at the start of the application."""
        return req.res.json(await self.shared.refresh_all())

    @post("/<int:workspace_id>/save")
    @transactional
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
        Descriptor(HttpStatus.CONFLICT, "No shared file, or it has changed"),
    )
    async def save(
        self, req: Request, workspace_id: int
    ) -> Response[SharedWorkspaceResponse]:
        """Writes the workspace to its file, without values of secret variables."""
        return req.res.json(await self.shared.save(workspace_id))
