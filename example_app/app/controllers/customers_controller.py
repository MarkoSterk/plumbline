from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    RequestBody,
    consumes,
    get,
    open_api_docs,
    path,
    post,
    produces,
    put,
)
from patera.injectable import Inject

from app.schemas.customer import CustomerInput, CustomerResponse
from app.services.customers_service import CustomersService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/customers", tags=["Customers"])
class CustomersController(Controller["App"]):
    customers: Inject[CustomersService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def index(self, req: Request) -> Response[list[CustomerResponse]]:
        """List customers"""
        return req.res.json(self.customers.all())

    @get("/<int:customer_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(Descriptor(HttpStatus.NOT_FOUND, "No such customer"))
    async def read(self, req: Request, customer_id: int) -> Response[CustomerResponse]:
        """Get a customer"""
        return req.res.json(self.customers.get(customer_id))

    @post("/")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.CONFLICT, "The email address is already known"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid customer"),
    )
    async def create(
        self, req: Request, data: RequestBody[CustomerInput]
    ) -> Response[CustomerResponse]:
        """Add a customer"""
        return req.res.json(self.customers.create(data))

    @put("/<int:customer_id>")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.NOT_FOUND, "No such customer"),
        Descriptor(HttpStatus.CONFLICT, "The email address is already known"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid customer"),
    )
    async def replace(
        self, req: Request, customer_id: int, data: RequestBody[CustomerInput]
    ) -> Response[CustomerResponse]:
        """Replace a customer"""
        return req.res.json(self.customers.replace(customer_id, data))
