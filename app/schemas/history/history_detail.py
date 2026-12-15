from app.schemas.draft import RequestDraft
from app.schemas.exchange import SendResult

from .history_summary import HistorySummary


class HistoryDetail(HistorySummary):
    collection_id: int | None
    draft: RequestDraft
    result: SendResult
