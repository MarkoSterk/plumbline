from pydantic import BaseModel


class HistoryPlace(BaseModel):
    workspace_id: int
