from datetime import date

from pydantic import BaseModel, Field

from .address import Address


class CustomerInput(BaseModel):
    name: str = Field(min_length=1, max_length=100, examples=["Grace Hopper"])
    email: str = Field(
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", examples=["grace@example.com"]
    )
    birth_date: date | None = None
    newsletter: bool = False
    address: Address
