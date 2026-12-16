from pydantic import BaseModel

from .order_status import OrderStatus


class OrderQuery(BaseModel):
    customer_id: int | None = None
    status: OrderStatus | None = None
