from pydantic import BaseModel, Field


class ImportInput(BaseModel):
    workspace_id: int = Field(description="Where collections and environments go.")
    content: str = Field(
        min_length=1,
        description="An OpenAPI document (JSON or YAML), or a collection, environment "
        "or workspace file (JSON), the URL of one, or a cURL command.",
    )
