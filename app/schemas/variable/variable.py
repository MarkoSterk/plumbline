from pydantic import BaseModel


class Variable(BaseModel):
    key: str = ""
    value: str = ""
    enabled: bool = True
    secret: bool = False
