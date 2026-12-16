from typing import TYPE_CHECKING

from patera import Service

from app.schemas.feedback import FeedbackInput, FeedbackResponse

if TYPE_CHECKING:
    from app import App  # noqa: F401


class FeedbackService(Service["App"]):
    """The feedback, kept in memory until the application stops."""

    def init(self) -> None:
        self._entries: list[FeedbackResponse] = []

    def all(self) -> list[FeedbackResponse]:
        return self._entries

    def create(self, data: FeedbackInput) -> FeedbackResponse:
        entry = FeedbackResponse(id=len(self._entries) + 1, **data.model_dump())
        self._entries.append(entry)
        return entry
