from pydantic import BaseModel, Field


class Address(BaseModel):
    street: str = Field(min_length=1, examples=["Main Street 1"])
    city: str = Field(min_length=1, examples=["Ljubljana"])
    postal_code: str = Field(min_length=3, max_length=10, examples=["1000"])
    country: str = Field("SI", pattern="^[A-Z]{2}$", description="ISO code.")
