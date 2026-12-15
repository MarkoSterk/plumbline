from pydantic import BaseModel, ConfigDict

from app.schemas.draft import AuthConfig
from app.schemas.variable import Variable


class CollectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    name: str
    description: str
    auth: AuthConfig
    variables: list[Variable]
    position: int
