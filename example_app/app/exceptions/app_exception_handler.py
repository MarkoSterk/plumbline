from typing import TYPE_CHECKING

from patera import HttpStatus, Request, Response
from patera.exceptions import ExceptionHandler, exception_handler, handles

from .missing_item import MissingItem
from .refused_change import RefusedChange

if TYPE_CHECKING:
    from app import App  # noqa: F401


@exception_handler
class ApplicationErrors(ExceptionHandler["App"]):
    """Answers the application's own exceptions with problem responses."""

    @handles(MissingItem)
    async def missing_item(self, req: Request, exc: MissingItem) -> Response:
        return req.res.problem("Not found", str(exc), HttpStatus.NOT_FOUND)

    @handles(RefusedChange)
    async def refused_change(self, req: Request, exc: RefusedChange) -> Response:
        return req.res.problem("Change refused", str(exc), HttpStatus.CONFLICT)
