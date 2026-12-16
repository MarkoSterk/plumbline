from datetime import datetime

from .product_input import ProductInput


class ProductResponse(ProductInput):
    id: int
    image_name: str | None = None
    created_at: datetime
