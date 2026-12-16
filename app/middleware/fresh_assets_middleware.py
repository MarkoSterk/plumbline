from typing import TYPE_CHECKING

from patera import Request, Response
from patera.middleware import MiddlewareBase, middleware

if TYPE_CHECKING:
    from app import App  # noqa: F401


@middleware(order=20)
class FreshAssetsMiddleware(MiddlewareBase["App"]):
    """
    Makes browsers ask whether scripts and styles changed, so that an updated
    application never runs with parts of the version before. Unchanged files
    are still answered without their content.
    """

    run_on_static = True

    async def middleware(self, req: Request) -> Response:
        res = await self.next(req)
        res.set_header("Cache-Control", "no-cache")
        return res
