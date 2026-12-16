from pydantic import BaseModel

from .product_response import ProductResponse


class ProductPage(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
