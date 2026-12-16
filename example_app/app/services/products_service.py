from datetime import UTC, datetime
from typing import TYPE_CHECKING

from patera import Service, UploadedFile

from app.exceptions.missing_item import MissingItem
from app.exceptions.refused_change import RefusedChange
from app.schemas.product import (
    ProductCategory,
    ProductInput,
    ProductPage,
    ProductQuery,
    ProductResponse,
)

if TYPE_CHECKING:
    from app import App  # noqa: F401


class ProductsService(Service["App"]):
    """The products, kept in memory until the application stops."""

    def init(self) -> None:
        self._products: dict[int, ProductResponse] = {}
        self._last_id = 0
        for name, category, price, stock in (
            ("Oak desk", ProductCategory.FURNITURE, 289.0, 8),
            ("Reading lamp", ProductCategory.LIGHTING, 39.5, 25),
            ("Notebook", ProductCategory.STATIONERY, 4.2, 0),
        ):
            self.create(
                ProductInput(name=name, category=category, price=price, stock=stock)
            )

    def find(self, query: ProductQuery) -> ProductPage:
        found = [
            product
            for product in self._products.values()
            if (not query.search or query.search.lower() in product.name.lower())
            and (query.category is None or product.category is query.category)
            and (query.max_price is None or product.price <= query.max_price)
            and (not query.in_stock or product.stock > 0)
        ]
        start = (query.page - 1) * query.page_size
        return ProductPage(
            items=found[start : start + query.page_size],
            total=len(found),
            page=query.page,
        )

    def get(self, product_id: int) -> ProductResponse:
        if product_id not in self._products:
            raise MissingItem("product", product_id)
        return self._products[product_id]

    def create(self, data: ProductInput) -> ProductResponse:
        self._last_id += 1
        product = ProductResponse(
            id=self._last_id, created_at=datetime.now(UTC), **data.model_dump()
        )
        self._products[product.id] = product
        return product

    def replace(self, product_id: int, data: ProductInput) -> ProductResponse:
        product = self.get(product_id).model_copy(update=data.model_dump())
        self._products[product_id] = product
        return product

    def change_stock(self, product_id: int, change: int) -> ProductResponse:
        product = self.get(product_id)
        if product.stock + change < 0:
            raise RefusedChange(f"Only {product.stock} of {product.name!r} in stock.")
        product.stock += change
        return product

    def set_image(self, product_id: int, image: UploadedFile) -> ProductResponse:
        """Only remembers the name; the content is not kept."""
        product = self.get(product_id)
        product.image_name = image.filename
        return product

    def delete(self, product_id: int) -> None:
        self.get(product_id)
        del self._products[product_id]

    def count(self) -> int:
        return len(self._products)
