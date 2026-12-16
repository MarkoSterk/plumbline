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

from app.schemas.collection import CollectionInput, CollectionResponse
from app.services.collections_service import CollectionsService
from app.services.transfer_service import TransferService
from app.utils.download_name import DownloadName

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/collections")
class CollectionsController(Controller["App"]):
    collections: Inject[CollectionsService]
    transfer: Inject[TransferService]

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid collection"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def create(
        self, req: Request, data: RequestBody[CollectionInput]
    ) -> Response[CollectionResponse]:
        collection = await self.collections.create(data)
        return req.res.json(CollectionResponse.model_validate(collection))

    @put("/<int:collection_id>")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid collection"),
        Descriptor(HttpStatus.NOT_FOUND, "No such collection or workspace"),
    )
    async def update(
        self, req: Request, collection_id: int, data: RequestBody[CollectionInput]
    ) -> Response[CollectionResponse]:
        collection = await self.collections.update(collection_id, data)
        return req.res.json(CollectionResponse.model_validate(collection))

    @delete("/<int:collection_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such collection"),
    )
    async def remove(self, req: Request, collection_id: int) -> Response:
        await self.collections.delete(collection_id)
        return req.res.no_content()

    @post("/<int:collection_id>/duplicate")
    @transactional
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such collection"),
    )
    async def duplicate(
        self, req: Request, collection_id: int
    ) -> Response[CollectionResponse]:
        collection = await self.collections.duplicate(collection_id)
        return req.res.json(CollectionResponse.model_validate(collection))

    @get("/<int:collection_id>/export")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such collection"),
    )
    async def export(self, req: Request, collection_id: int) -> Response:
        """A file in the Postman format, without values of secret variables."""
        collection = await self.collections.get(collection_id)
        content = await self.transfer.export_collection(collection)
        disposition = DownloadName.disposition(collection.name, ".collection.json")
        return req.res.json(content).set_header("Content-Disposition", disposition)
