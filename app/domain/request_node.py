from dataclasses import dataclass

from app.schemas.draft import RequestDraft


@dataclass
class RequestNode:
    """A saved request, apart from the database."""

    name: str
    draft: RequestDraft
