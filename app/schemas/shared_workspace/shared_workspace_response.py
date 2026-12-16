from pydantic import BaseModel, Field

from .shared_status import SharedStatus


class SharedWorkspaceResponse(BaseModel):
    """What happened when a shared file was last read or written."""

    file: str
    status: SharedStatus
    workspace_id: int | None = None
    name: str = ""
    message: str = Field("", description="Why reading the file failed.")
    copy_name: str = Field(
        "", description="The workspace that keeps local changes the file replaced."
    )
    warnings: list[str] = []
    checked_at: int = Field(description="Milliseconds since 1970.")
