from datetime import UTC, datetime
from typing import TYPE_CHECKING, ClassVar

from patera import Service
from patera.injectable import Inject

from app.exceptions.missing_item import MissingItem
from app.exceptions.refused_change import RefusedChange
from app.schemas.order import (
    OrderInput,
    OrderLineInput,
    OrderLineResponse,
    OrderQuery,
    OrderResponse,
    OrderStatus,
)

from .customers_service import CustomersService
from .products_service import ProductsService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class OrdersService(Service["App"]):
    """The orders, kept in memory until the application stops."""

    customers: Inject[CustomersService]
    products: Inject[ProductsService]

    _NEXT: ClassVar[dict[OrderStatus, set[OrderStatus]]] = {
        OrderStatus.OPEN: {OrderStatus.PAID, OrderStatus.CANCELLED},
        OrderStatus.PAID: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
        OrderStatus.SHIPPED: set(),
        OrderStatus.CANCELLED: set(),
    }

    def init(self) -> None:
        self._orders: dict[int, OrderResponse] = {}
        self._by_key: dict[str, int] = {}
        self.create(
            OrderInput(customer_id=1, lines=[OrderLineInput(product_id=2, quantity=2)])
        )

    def find(self, query: OrderQuery) -> list[OrderResponse]:
        return [
            order
            for order in self._orders.values()
            if (query.customer_id is None or order.customer_id == query.customer_id)
            and (query.status is None or order.status is query.status)
        ]

    def get(self, order_id: int) -> OrderResponse:
        if order_id not in self._orders:
            raise MissingItem("order", order_id)
        return self._orders[order_id]

    def create(self, data: OrderInput, key: str | None = None) -> OrderResponse:
        if key and key in self._by_key:
            return self.get(self._by_key[key])
        self.customers.get(data.customer_id)
        wanted: dict[int, int] = {}
        for line in data.lines:
            wanted[line.product_id] = wanted.get(line.product_id, 0) + line.quantity
        # Everything is checked first, so that a refused order changes nothing.
        for product_id, quantity in wanted.items():
            product = self.products.get(product_id)
            if product.stock < quantity:
                raise RefusedChange(
                    f"Only {product.stock} of {product.name!r} in stock."
                )
        for product_id, quantity in wanted.items():
            self.products.change_stock(product_id, -quantity)

        lines = [
            OrderLineResponse(
                **line.model_dump(),
                unit_price=self.products.get(line.product_id).price,
            )
            for line in data.lines
        ]
        order = OrderResponse(
            id=len(self._orders) + 1,
            customer_id=data.customer_id,
            status=OrderStatus.OPEN,
            lines=lines,
            total=round(sum(line.unit_price * line.quantity for line in lines), 2),
            note=data.note,
            created_at=datetime.now(UTC),
        )
        self._orders[order.id] = order
        if key:
            self._by_key[key] = order.id
        return order

    def change_status(self, order_id: int, status: OrderStatus) -> OrderResponse:
        order = self.get(order_id)
        if status not in self._NEXT[order.status]:
            raise RefusedChange(
                f"An order that is {order.status} cannot become {status}."
            )
        order.status = status
        return order

    def count(self) -> int:
        return len(self._orders)
