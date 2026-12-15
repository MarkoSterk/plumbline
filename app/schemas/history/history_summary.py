from pydantic import BaseModel, ConfigDict


class HistorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: int
    method: str
    url: str
    status: int | None
    duration_ms: float
    request_id: int | None
