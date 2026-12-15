from pydantic import BaseModel, ConfigDict

from app.schemas.draft import AuthConfig


class FolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    collection_id: int
    parent_id: int | None
    name: str
    description: str
    auth: AuthConfig
    position: int
