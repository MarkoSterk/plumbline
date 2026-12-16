from pydantic import BaseModel, Field

from app.schemas.draft import RequestDraft

from .import_kind import ImportKind


class ImportResult(BaseModel):
    """What was imported. A cURL command gives an unsaved ``draft``."""

    kind: ImportKind
    name: str
    id: int | None = None
    draft: RequestDraft | None = None
    collections: int = Field(0, description="How many an API was turned into.")
    requests: int = Field(0, description="How many an API was turned into.")
    warnings: list[str] = []
