from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from patera import HttpStatus, Request, Response
from patera.middleware import MiddlewareBase, middleware

from .local_only_config import LocalOnlyConfig

if TYPE_CHECKING:
    from app import App  # noqa: F401


@middleware(order=10)
class LocalOnlyMiddleware(MiddlewareBase["App", LocalOnlyConfig]):
    """
    Refuses requests that a website could make a browser send here. The API
    holds credentials and can reach everything on this computer, so it only
    answers under its own local names and to pages it served itself.
    """

    async def middleware(self, req: Request) -> Response:
        host = req.headers.get("host", "")
        if urlsplit(f"//{host}").hostname not in self.configs.ALLOWED_HOSTS:
            return self.refuse(req, "This host name is not allowed.")
        origin = req.headers.get("origin")
        if origin is not None and urlsplit(origin).netloc != host:
            return self.refuse(req, "Requests from other origins are not allowed.")
        return await self.next(req)

    def refuse(self, req: Request, detail: str) -> Response:
        return req.res.problem("Refused", detail, HttpStatus.FORBIDDEN)
