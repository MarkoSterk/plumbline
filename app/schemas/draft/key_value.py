from pydantic import BaseModel


class KeyValue(BaseModel):
    """One row of a query, header or form table."""

    key: str = ""
    value: str = ""
    enabled: bool = True
    description: str = ""
