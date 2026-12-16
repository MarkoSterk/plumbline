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
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.exchange import SendInput, SendResult
from app.schemas.snippet import SnippetInput, SnippetResponse
from app.services.exchange_service import ExchangeService
from app.services.snippets_service import SnippetsService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/exchanges")
class ExchangeController(Controller["App"]):
    exchanges: Inject[ExchangeService]
    snippets: Inject[SnippetsService]

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid draft"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def send(
        self, req: Request, data: RequestBody[SendInput]
    ) -> Response[SendResult]:
        """Sends a draft. A failed exchange is a result with an ``error``."""
        return req.res.json(await self.exchanges.send(data))

    @delete("/<string:run_id>")
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    async def cancel(self, req: Request, run_id: str) -> Response:
        """Stops an exchange that is still running."""
        self.exchanges.cancel(run_id)
        return req.res.no_content()

    @post("/snippet")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Incomplete or invalid draft"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def snippet(
        self, req: Request, data: RequestBody[SnippetInput]
    ) -> Response[SnippetResponse]:
        """The request as code."""
        return req.res.json(SnippetResponse(code=await self.snippets.write(data)))
