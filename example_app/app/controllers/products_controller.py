from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response, UploadedFile
from patera.controller import (
    Controller,
    Descriptor,
    Files,
    QueryParams,
    RequestBody,
    consumes,
    delete,
    get,
    open_api_docs,
    patch,
    path,
    post,
    produces,
    put,
)
from patera.injectable import Inject

from app.schemas.product import (
    ImageDetails,
    ProductInput,
    ProductPage,
    ProductQuery,
    ProductResponse,
    StockChange,
)
from app.services.products_service import ProductsService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/products", tags=["Products"])
class ProductsController(Controller["App"]):
    products: Inject[ProductsService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid query parameters"),
    )
    async def index(
        self, req: Request, query: QueryParams[ProductQuery]
    ) -> Response[ProductPage]:
        """List products"""
        return req.res.json(self.products.find(query))

    @get("/<int:product_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(Descriptor(HttpStatus.NOT_FOUND, "No such product"))
    async def read(self, req: Request, product_id: int) -> Response[ProductResponse]:
        """Get a product"""
        return req.res.json(self.products.get(product_id))

    @post("/")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid product"),
    )
    async def create(
        self, req: Request, data: RequestBody[ProductInput]
    ) -> Response[ProductResponse]:
        """Add a product"""
        return req.res.json(self.products.create(data))

    @put("/<int:product_id>")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.NOT_FOUND, "No such product"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid product"),
    )
    async def replace(
        self, req: Request, product_id: int, data: RequestBody[ProductInput]
    ) -> Response[ProductResponse]:
        """Replace a product"""
        return req.res.json(self.products.replace(product_id, data))

    @patch("/<int:product_id>/stock")
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.NOT_FOUND, "No such product"),
        Descriptor(HttpStatus.CONFLICT, "Not enough in stock"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid change"),
    )
    async def change_stock(
        self, req: Request, product_id: int, data: RequestBody[StockChange]
    ) -> Response[ProductResponse]:
        """Add or remove stock"""
        return req.res.json(self.products.change_stock(product_id, data.change))

    @post("/<int:product_id>/image")
    @consumes(MediaType.MULTIPART_FORM_DATA)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such product"),
        Descriptor(HttpStatus.PAYLOAD_TOO_LARGE, "The image is too large"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a multipart form"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "No image or text was sent"),
    )
    async def upload_image(
        self,
        req: Request,
        product_id: int,
        details: RequestBody[ImageDetails],
        image: Files[UploadedFile],
    ) -> Response[ProductResponse]:
        """Upload a product image"""
        return req.res.json(self.products.set_image(product_id, image))

    @delete("/<int:product_id>")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.NO_CONTENT)
    @open_api_docs(Descriptor(HttpStatus.NOT_FOUND, "No such product"))
    async def remove(self, req: Request, product_id: int) -> Response:
        """Delete a product"""
        self.products.delete(product_id)
        return req.res.no_content()
