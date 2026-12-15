from pydantic import BaseModel


class RedirectHop(BaseModel):
    status: int
    url: str
