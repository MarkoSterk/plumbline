from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    products: int
    orders: int
