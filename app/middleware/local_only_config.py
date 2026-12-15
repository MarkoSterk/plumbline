from pydantic import BaseModel, Field


class LocalOnlyConfig(BaseModel):
    ALLOWED_HOSTS: list[str] = Field(
        description="Host names, without port, the application may be opened under."
    )
