from pydantic import BaseModel


class HeaderPair(BaseModel):
    name: str
    value: str
