from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    Headers,
    QueryParams,
    RequestBody,
    consumes,
    get,
    open_api_docs,
    patch,
    path,
    post,
    produces,
)
from patera.injectable import Inject

from app.schemas.order import (
    OrderHeaders,
    OrderInput,
    OrderQuery,
    OrderResponse,
    StatusChange,
)
from app.services.orders_service import OrdersService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/orders", tags=["Orders"])
class OrdersController(Controller["App"]):
    orders: Inject[OrdersService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def index(
        self, req: Request, query: QueryParams[OrderQuery]
    ) -> Response[list[OrderResponse]]:
        """List orders"""
        return req.res.json(self.orders.find(query))

    @get("/<int:order_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(Descriptor(HttpStatus.NOT_FOUND, "No such order"))
    async def read(self, req: Request, order_id: int) -> Response[OrderResponse]:
        """Get an order"""
        return req.res.json(self.orders.get(order_id))

    @post("/")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.NOT_FOUND, "No such customer or product"),
        Descriptor(HttpStatus.CONFLICT, "Not enough in stock"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid order"),
    )
    async def create(
        self,
        req: Request,
        data: RequestBody[OrderInput],
        headers: Headers[OrderHeaders],
    ) -> Response[OrderResponse]:
        """Place an order"""
        return req.res.json(self.orders.create(data, headers.idempotency_key))

    @patch("/<int:order_id>/status")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.NOT_FOUND, "No such order"),
        Descriptor(HttpStatus.CONFLICT, "The order cannot get this status"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid status"),
    )
    async def change_status(
        self, req: Request, order_id: int, data: RequestBody[StatusChange]
    ) -> Response[OrderResponse]:
        """Change the status of an order"""
        return req.res.json(self.orders.change_status(order_id, data.status))
