from pydantic import BaseModel, Field

from app.schemas.draft import AuthConfig


class FolderInput(BaseModel):
    collection_id: int
    parent_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    auth: AuthConfig = AuthConfig()
