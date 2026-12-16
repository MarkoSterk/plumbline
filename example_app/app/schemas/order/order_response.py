from datetime import datetime

from pydantic import BaseModel

from .order_line_response import OrderLineResponse
from .order_status import OrderStatus


class OrderResponse(BaseModel):
    id: int
    customer_id: int
    status: OrderStatus
    lines: list[OrderLineResponse]
    total: float
    note: str | None = None
    created_at: datetime
