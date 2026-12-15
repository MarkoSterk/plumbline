from pydantic import BaseModel

from app.schemas.draft import RequestDraft

from .import_kind import ImportKind


class ImportResult(BaseModel):
    """What was imported. A cURL command gives an unsaved ``draft``."""

    kind: ImportKind
    name: str
    id: int | None = None
    draft: RequestDraft | None = None
    warnings: list[str] = []
