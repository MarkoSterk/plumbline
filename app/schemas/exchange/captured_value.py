from pydantic import BaseModel

from app.schemas.draft import VariableScopeName


class CapturedValue(BaseModel):
    variable: str
    scope: VariableScopeName
    value: str = ""
    error: str = ""
