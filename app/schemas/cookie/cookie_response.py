from pydantic import BaseModel


class CookieResponse(BaseModel):
    """A cookie kept from an earlier response."""

    domain: str
    path: str
    name: str
    value: str
    expires: int | None = None
