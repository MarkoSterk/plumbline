from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import Controller, delete, get, path, produces
from patera.injectable import Inject

from app.schemas.cookie import CookieResponse
from app.services.http_sender import HttpSender

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/cookies")
class CookiesController(Controller["App"]):
    sender: Inject[HttpSender]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def index(self, req: Request) -> Response[list[CookieResponse]]:
        """Cookies that tested APIs have set since the application started."""
        return req.res.json(self.sender.cookies())

    @delete("/")
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    async def clear(self, req: Request) -> Response:
        self.sender.clear_cookies()
        return req.res.no_content()
