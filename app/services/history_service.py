from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.domain.prepared_request import PreparedRequest
from app.exceptions.missing_item import MissingItem
from app.models import HistoryEntry
from app.repositories.history_repository import HistoryRepository
from app.repositories.requests_repository import RequestsRepository
from app.schemas.exchange import BodyEncoding, ScriptReport, SendInput, SendResult
from app.schemas.history import HistoryQuery, HistorySummary
from app.utils.clock import Clock

from .history_config import HistoryConfig

if TYPE_CHECKING:
    from app import App  # noqa: F401


class HistoryService(Service["App", HistoryConfig]):
    """Remembers sent requests, without the credentials that were filled in."""

    HIDDEN = "(hidden)"

    history: Inject[HistoryRepository]
    requests: Inject[RequestsRepository]

    async def record(
        self,
        data: SendInput,
        prepared: PreparedRequest,
        result: SendResult,
        collection_id: int | None,
    ) -> int:
        kept = self._without_secrets(result, prepared)
        # The saved request may have been deleted while it was being sent.
        request_id = data.request_id
        if request_id is not None and await self.requests.get(request_id) is None:
            request_id = None
        entry = await self.history.create_and_flush(
            workspace_id=data.workspace_id,
            created_at=Clock.now_ms(),
            method=prepared.method,
            url=prepared.display_url,
            status=result.response.status if result.response else None,
            duration_ms=result.duration_ms,
            request_id=request_id,
            collection_id=collection_id,
            draft=data.draft.model_dump(mode="json"),
            result=kept.model_dump(mode="json"),
        )
        await self.history.prune(data.workspace_id, self.configs.MAX_ENTRIES)
        return entry.id

    def _without_secrets(
        self, result: SendResult, prepared: PreparedRequest
    ) -> SendResult:
        kept = result.model_copy(deep=True)
        for header in kept.sent.headers:
            if header.name.lower() in prepared.secret_headers:
                header.value = self.HIDDEN
        for captured in kept.captured:
            captured.value = captured.value and self.HIDDEN
        response = kept.response
        if response and len(response.body) > self.configs.MAX_BODY_CHARS:
            response.truncated = True
            # Part of a Base64 text is of no use.
            response.body = (
                response.body[: self.configs.MAX_BODY_CHARS]
                if response.body_encoding is BodyEncoding.TEXT
                else ""
            )
        return kept

    async def search(self, query: HistoryQuery) -> list[HistorySummary]:
        rows = await self.history.summaries(
            query.workspace_id, query.search.strip(), query.limit
        )
        return [HistorySummary.model_validate(row) for row in rows]

    async def get(self, entry_id: int) -> HistoryEntry:
        entry = await self.history.get(entry_id)
        if entry is None:
            raise MissingItem("history entry", entry_id)
        return entry

    async def set_tests(self, entry_id: int, report: ScriptReport) -> None:
        """Adds what test code found that ran outside of the server."""
        entry = await self.get(entry_id)
        entry.result = {**entry.result, "tests": report.model_dump(mode="json")}
        await self.history.flush()

    async def delete(self, entry_id: int) -> None:
        await self.history.delete(await self.get(entry_id))
        await self.history.flush()

    async def clear(self, workspace_id: int) -> None:
        await self.history.clear(workspace_id)
