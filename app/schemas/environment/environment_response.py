from pydantic import BaseModel, ConfigDict

from app.schemas.variable import Variable


class EnvironmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    name: str
    is_global: bool
    variables: list[Variable]
