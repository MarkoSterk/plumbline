from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    RequestBody,
    consumes,
    delete,
    open_api_docs,
    path,
    post,
    produces,
    put,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.folder import FolderInput, FolderResponse
from app.services.folders_service import FoldersService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/folders")
class FoldersController(Controller["App"]):
    folders: Inject[FoldersService]

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid folder"),
        Descriptor(HttpStatus.NOT_FOUND, "No such collection or folder"),
        Descriptor(HttpStatus.CONFLICT, "Folder of another collection"),
    )
    async def create(
        self, req: Request, data: RequestBody[FolderInput]
    ) -> Response[FolderResponse]:
        folder = await self.folders.create(data)
        return req.res.json(FolderResponse.model_validate(folder))

    @put("/<int:folder_id>")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid folder"),
        Descriptor(HttpStatus.NOT_FOUND, "No such folder"),
        Descriptor(HttpStatus.CONFLICT, "Folders are moved with /api/tree/move"),
    )
    async def update(
        self, req: Request, folder_id: int, data: RequestBody[FolderInput]
    ) -> Response[FolderResponse]:
        folder = await self.folders.update(folder_id, data)
        return req.res.json(FolderResponse.model_validate(folder))

    @delete("/<int:folder_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such folder"),
    )
    async def remove(self, req: Request, folder_id: int) -> Response:
        await self.folders.delete(folder_id)
        return req.res.no_content()
