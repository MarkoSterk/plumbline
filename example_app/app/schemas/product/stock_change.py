from pydantic import BaseModel, Field


class StockChange(BaseModel):
    change: int = Field(
        description="Pieces added, or removed when negative.", examples=[5]
    )
