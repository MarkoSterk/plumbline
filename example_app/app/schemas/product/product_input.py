from pydantic import BaseModel, Field

from .product_category import ProductCategory


class ProductInput(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["Standing desk"])
    category: ProductCategory
    price: float = Field(gt=0, description="In euros.", examples=[349.9])
    stock: int = Field(0, ge=0, description="Pieces in store.", examples=[12])
    tags: list[str] = Field([], examples=[["oak", "adjustable"]])
    description: str | None = Field(None, max_length=1000)
