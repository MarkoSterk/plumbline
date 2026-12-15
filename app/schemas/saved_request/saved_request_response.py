from app.schemas.draft import RequestDraft

from .saved_request_summary import SavedRequestSummary


class SavedRequestResponse(SavedRequestSummary):
    draft: RequestDraft
    updated_at: int
