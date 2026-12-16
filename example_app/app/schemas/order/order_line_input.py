from pydantic import BaseModel, Field


class OrderLineInput(BaseModel):
    product_id: int = Field(examples=[1])
    quantity: int = Field(1, ge=1, le=100)
