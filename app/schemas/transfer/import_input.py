from pydantic import BaseModel, Field


class ImportInput(BaseModel):
    workspace_id: int = Field(description="Where a collection or environment goes.")
    content: str = Field(
        min_length=1,
        description="A collection, environment or workspace file (JSON), or a cURL command.",
    )
