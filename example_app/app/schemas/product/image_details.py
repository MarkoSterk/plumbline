from pydantic import BaseModel, Field


class ImageDetails(BaseModel):
    """The text fields sent along with an image."""

    alt_text: str = Field(
        min_length=1, description="What the image shows.", examples=["A wooden desk"]
    )
