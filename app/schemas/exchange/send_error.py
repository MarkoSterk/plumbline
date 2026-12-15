from pydantic import BaseModel

from .send_error_kind import SendErrorKind


class SendError(BaseModel):
    """Why there is no response."""

    kind: SendErrorKind
    message: str
    detail: str = ""
