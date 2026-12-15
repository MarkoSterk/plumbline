from pydantic import BaseModel


class FileReference(BaseModel):
    """A stored file used by a draft."""

    id: int
    name: str = ""
    size: int = 0
