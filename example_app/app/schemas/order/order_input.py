from pydantic import BaseModel, Field

from .order_line_input import OrderLineInput


class OrderInput(BaseModel):
    customer_id: int = Field(examples=[1])
    lines: list[OrderLineInput] = Field(min_length=1)
    note: str | None = Field(None, examples=["Please ring twice"])
