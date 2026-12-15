from pydantic import BaseModel


class Timing(BaseModel):
    """Milliseconds spent in each phase, added up over redirects."""

    connect: float = 0
    tls: float = 0
    send: float = 0
    wait: float = 0
    download: float = 0
