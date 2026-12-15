from pydantic import BaseModel, Field

from app.schemas.draft import AuthConfig, AuthType
from app.schemas.variable import Variable


class CollectionInput(BaseModel):
    workspace_id: int
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    auth: AuthConfig = AuthConfig(type=AuthType.NONE)
    variables: list[Variable] = []
