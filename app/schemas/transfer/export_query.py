from pydantic import BaseModel, Field


class ExportQuery(BaseModel):
    include_secrets: bool = Field(
        False, description="Writes the values of secret variables to the file too."
    )
