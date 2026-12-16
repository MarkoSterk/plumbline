from typing import TYPE_CHECKING

from patera import HttpStatus, Request, Response
from patera.exceptions import ExceptionHandler, exception_handler, handles

from .invalid_change import InvalidChange
from .invalid_draft import InvalidDraft
from .invalid_import import InvalidImport
from .missing_item import MissingItem

if TYPE_CHECKING:
    from app import App  # noqa: F401


@exception_handler
class ApplicationErrors(ExceptionHandler["App"]):
    """Answers the application's own exceptions with problem responses."""

    @handles(MissingItem)
    async def missing_item(self, req: Request, exc: MissingItem) -> Response:
        return req.res.problem("Not found", str(exc), HttpStatus.NOT_FOUND)

    @handles(InvalidChange)
    async def invalid_change(self, req: Request, exc: InvalidChange) -> Response:
        return req.res.problem("Change refused", str(exc), HttpStatus.CONFLICT)

    @handles(InvalidImport)
    async def invalid_import(self, req: Request, exc: InvalidImport) -> Response:
        return req.res.problem(
            "Import failed", str(exc), HttpStatus.UNPROCESSABLE_ENTITY
        )

    @handles(InvalidDraft)
    async def invalid_draft(self, req: Request, exc: InvalidDraft) -> Response:
        return req.res.problem(
            "Incomplete request", str(exc), HttpStatus.UNPROCESSABLE_ENTITY
        )
