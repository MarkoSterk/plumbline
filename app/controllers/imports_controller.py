from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    RequestBody,
    consumes,
    open_api_docs,
    path,
    post,
    produces,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.transfer import ImportInput, ImportResult
from app.services.transfer_service import TransferService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/imports")
class ImportsController(Controller["App"]):
    transfer: Inject[TransferService]

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Content that is not recognized"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def create(
        self, req: Request, data: RequestBody[ImportInput]
    ) -> Response[ImportResult]:
        """Imports an API, collection, environment or workspace, or reads cURL."""
        return req.res.json(await self.transfer.import_text(data))
