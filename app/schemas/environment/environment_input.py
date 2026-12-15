from pydantic import BaseModel, Field

from app.schemas.variable import Variable


class EnvironmentInput(BaseModel):
    workspace_id: int
    name: str = Field(min_length=1, max_length=200)
    variables: list[Variable] = []
