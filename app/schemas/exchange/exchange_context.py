from pydantic import BaseModel

from app.schemas.draft import RequestDraft


class ExchangeContext(BaseModel):
    """A draft and the places its variables and inherited credentials come from."""

    draft: RequestDraft
    workspace_id: int
    environment_id: int | None = None
    collection_id: int | None = None
    folder_id: int | None = None
