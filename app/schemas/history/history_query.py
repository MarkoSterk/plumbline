from pydantic import Field

from .history_place import HistoryPlace


class HistoryQuery(HistoryPlace):
    search: str = ""
    limit: int = Field(200, ge=1, le=1000)
