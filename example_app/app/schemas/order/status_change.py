from pydantic import BaseModel, Field

from .order_status import OrderStatus


class StatusChange(BaseModel):
    status: OrderStatus = Field(examples=["paid"])
