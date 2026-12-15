from pydantic import BaseModel, Field

from app.schemas.draft import RequestDraft


class SavedRequestInput(BaseModel):
    collection_id: int
    folder_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    draft: RequestDraft = RequestDraft()
