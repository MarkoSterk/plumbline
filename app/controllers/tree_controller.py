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

from app.schemas.tree import TreeMove
from app.services.tree_service import TreeService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/tree")
class TreeController(Controller["App"]):
    tree: Inject[TreeService]

    @post("/move")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid move"),
        Descriptor(HttpStatus.NOT_FOUND, "No such item, collection or folder"),
        Descriptor(HttpStatus.CONFLICT, "A folder cannot be moved into itself"),
    )
    async def move(self, req: Request, data: RequestBody[TreeMove]) -> Response:
        """Moves a folder or request to another place or position."""
        await self.tree.move(data)
        return req.res.no_content()
