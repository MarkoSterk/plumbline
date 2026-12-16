from pydantic import BaseModel, Field


class OrderHeaders(BaseModel):
    idempotency_key: str | None = Field(
        None, description="Sending the same key again gives the same order."
    )
