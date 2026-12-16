from pydantic import BaseModel, Field


class FeedbackInput(BaseModel):
    email: str | None = Field(None, examples=["ada@example.com"])
    rating: int = Field(ge=1, le=5, examples=[5])
    message: str = Field(min_length=1, examples=["Fast delivery, thank you!"])
