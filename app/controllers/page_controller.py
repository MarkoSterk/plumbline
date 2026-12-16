from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import Controller, get, path, produces

from app.schemas.draft import CheckOperator, ValueSource

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/")
class PageController(Controller["App"]):
    @get("/", open_api_spec=False)
    @produces(MediaType.TEXT_HTML, HttpStatus.OK)
    async def index(self, req: Request) -> Response:
        """The workbench page."""
        return await req.res.html(
            "index.html",
            {
                "title": self.app.app_name,
                "sources": list(ValueSource),
                "operators": list(CheckOperator),
            },
        )
