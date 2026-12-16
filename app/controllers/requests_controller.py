from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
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

from app.schemas.saved_request import SavedRequestInput, SavedRequestResponse
from app.services.requests_service import RequestsService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/requests")
class RequestsController(Controller["App"]):
    requests: Inject[RequestsService]

    @get("/<int:request_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such request"),
    )
    async def read(
        self, req: Request, request_id: int
    ) -> Response[SavedRequestResponse]:
        request = await self.requests.get(request_id)
        return req.res.json(SavedRequestResponse.model_validate(request))

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid request"),
        Descriptor(HttpStatus.NOT_FOUND, "No such collection or folder"),
        Descriptor(HttpStatus.CONFLICT, "Folder of another collection"),
    )
    async def create(
        self, req: Request, data: RequestBody[SavedRequestInput]
    ) -> Response[SavedRequestResponse]:
        request = await self.requests.create(data)
        return req.res.json(SavedRequestResponse.model_validate(request))

    @put("/<int:request_id>")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid request"),
        Descriptor(HttpStatus.NOT_FOUND, "No such request"),
        Descriptor(HttpStatus.CONFLICT, "Folder of another collection"),
    )
    async def update(
        self, req: Request, request_id: int, data: RequestBody[SavedRequestInput]
    ) -> Response[SavedRequestResponse]:
        request = await self.requests.update(request_id, data)
        return req.res.json(SavedRequestResponse.model_validate(request))

    @delete("/<int:request_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such request"),
    )
    async def remove(self, req: Request, request_id: int) -> Response:
        await self.requests.delete(request_id)
        return req.res.no_content()

    @post("/<int:request_id>/duplicate")
    @transactional
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such request"),
    )
    async def duplicate(
        self, req: Request, request_id: int
    ) -> Response[SavedRequestResponse]:
        request = await self.requests.duplicate(request_id)
        return req.res.json(SavedRequestResponse.model_validate(request))
