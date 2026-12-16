from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response, UploadedFile
from patera.controller import (
    Controller,
    Descriptor,
    Files,
    consumes,
    open_api_docs,
    path,
    post,
    produces,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.stored_file import StoredFileResponse
from app.services.files_service import FilesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/files")
class FilesController(Controller["App"]):
    files: Inject[FilesService]

    @post("/")
    @transactional
    @consumes(MediaType.MULTIPART_FORM_DATA)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.PAYLOAD_TOO_LARGE, "The file is too large"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a multipart form"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "No file was sent"),
    )
    async def create(
        self, req: Request, file: Files[UploadedFile]
    ) -> Response[StoredFileResponse]:
        """Keeps a file for use in form fields and request bodies."""
        stored = await self.files.keep(file)
        return req.res.json(StoredFileResponse.model_validate(stored))
