from pydantic import BaseModel, Field


class HistoryConfig(BaseModel):
    MAX_ENTRIES: int = Field(
        ge=1, description="Older entries of a workspace are deleted."
    )
    MAX_BODY_CHARS: int = Field(
        ge=0, description="How much of a response body an entry keeps."
    )
