from pydantic import BaseModel

from .header_pair import HeaderPair


class SentRequest(BaseModel):
    """The request as it went out, with variables filled in."""

    method: str
    url: str
    headers: list[HeaderPair] = []
    body: str = ""
