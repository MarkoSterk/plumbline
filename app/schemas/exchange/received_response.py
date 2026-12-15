from pydantic import BaseModel

from .body_encoding import BodyEncoding
from .header_pair import HeaderPair
from .redirect_hop import RedirectHop


class ReceivedResponse(BaseModel):
    """The response of the tested API; ``status`` is whatever it answered."""

    status: int
    reason: str = ""
    http_version: str = ""
    url: str = ""
    headers: list[HeaderPair] = []
    content_type: str = ""
    body: str = ""
    body_encoding: BodyEncoding = BodyEncoding.TEXT
    size: int = 0
    wire_size: int = 0
    truncated: bool = False
    redirects: list[RedirectHop] = []
