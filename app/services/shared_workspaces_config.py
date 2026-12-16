from pydantic import BaseModel, Field


class SharedWorkspacesConfig(BaseModel):
    FILES: list[str] = Field(
        description="Exported workspaces to load at every start, one per file. "
        "Paths are relative to the folder the application runs in."
    )
