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
    produces,
    put,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.exchange import ScriptReport
from app.schemas.history import (
    HistoryDetail,
    HistoryPlace,
    HistoryQuery,
    HistorySummary,
)
from app.services.history_service import HistoryService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/history")
class HistoryController(Controller["App"]):
    history: Inject[HistoryService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def index(
        self, req: Request, query: QueryParams[HistoryQuery]
    ) -> Response[list[HistorySummary]]:
        """Sent requests of a workspace, newest first."""
        return req.res.json(await self.history.search(query))

    @get("/<int:entry_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such entry"),
    )
    async def read(self, req: Request, entry_id: int) -> Response[HistoryDetail]:
        entry = await self.history.get(entry_id)
        return req.res.json(HistoryDetail.model_validate(entry))

    @put("/<int:entry_id>/tests")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid report"),
        Descriptor(HttpStatus.NOT_FOUND, "No such entry"),
    )
    async def set_tests(
        self, req: Request, entry_id: int, data: RequestBody[ScriptReport]
    ) -> Response:
        """Keeps the results of JavaScript tests, which run in the window."""
        await self.history.set_tests(entry_id, data)
        return req.res.no_content()

    @delete("/<int:entry_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such entry"),
    )
    async def remove(self, req: Request, entry_id: int) -> Response:
        await self.history.delete(entry_id)
        return req.res.no_content()

    @delete("/")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def clear(self, req: Request, query: QueryParams[HistoryPlace]) -> Response:
        """Deletes every entry of a workspace."""
        await self.history.clear(query.workspace_id)
        return req.res.no_content()
