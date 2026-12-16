from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import Controller, get, path, produces
from patera.injectable import Inject

from app.schemas.health import HealthResponse
from app.services.orders_service import OrdersService
from app.services.products_service import ProductsService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/health", tags=["Health"])
class HealthController(Controller["App"]):
    orders: Inject[OrdersService]
    products: Inject[ProductsService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def read(self, req: Request) -> Response[HealthResponse]:
        """Check that the shop is running"""
        return req.res.json(
            HealthResponse(
                status="ok", products=self.products.count(), orders=self.orders.count()
            )
        )
