from typing import TYPE_CHECKING

from patera import Service

from app.exceptions.missing_item import MissingItem
from app.exceptions.refused_change import RefusedChange
from app.schemas.customer import Address, CustomerInput, CustomerResponse

if TYPE_CHECKING:
    from app import App  # noqa: F401


class CustomersService(Service["App"]):
    """The customers, kept in memory until the application stops."""

    def init(self) -> None:
        self._customers: dict[int, CustomerResponse] = {}
        self._last_id = 0
        self.create(
            CustomerInput(
                name="Ada Lovelace",
                email="ada@example.com",
                address=Address(
                    street="Analytical Road 1", city="Ljubljana", postal_code="1000"
                ),
            )
        )

    def all(self) -> list[CustomerResponse]:
        return list(self._customers.values())

    def get(self, customer_id: int) -> CustomerResponse:
        if customer_id not in self._customers:
            raise MissingItem("customer", customer_id)
        return self._customers[customer_id]

    def create(self, data: CustomerInput) -> CustomerResponse:
        self._check_email(data.email, None)
        self._last_id += 1
        return self._keep(self._last_id, data)

    def replace(self, customer_id: int, data: CustomerInput) -> CustomerResponse:
        self.get(customer_id)
        self._check_email(data.email, customer_id)
        return self._keep(customer_id, data)

    def _keep(self, customer_id: int, data: CustomerInput) -> CustomerResponse:
        customer = CustomerResponse(id=customer_id, **data.model_dump())
        self._customers[customer_id] = customer
        return customer

    def _check_email(self, email: str, own_id: int | None) -> None:
        for customer in self._customers.values():
            if customer.id != own_id and customer.email.lower() == email.lower():
                raise RefusedChange(f"{email} already belongs to a customer.")
