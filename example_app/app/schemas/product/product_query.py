from pydantic import BaseModel, Field

from .product_category import ProductCategory


class ProductQuery(BaseModel):
    search: str | None = Field(None, description="Part of the name.")
    category: ProductCategory | None = None
    max_price: float | None = Field(None, gt=0)
    in_stock: bool = Field(False, description="Leaves out what is sold out.")
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
