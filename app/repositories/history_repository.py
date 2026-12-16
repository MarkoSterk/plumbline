from typing import TYPE_CHECKING

from patera.database.sql import Repository
from sqlalchemy import delete, select
from sqlalchemy.engine import Row

from app.models import HistoryEntry

if TYPE_CHECKING:
    from app import App  # noqa: F401


class HistoryRepository(Repository[HistoryEntry, "App"]):
    model = HistoryEntry

    async def summaries(self, workspace_id: int, search: str, limit: int) -> list[Row]:
        """The newest entries without their (possibly large) JSON columns."""
        statement = (
            select(
                HistoryEntry.id,
                HistoryEntry.created_at,
                HistoryEntry.method,
                HistoryEntry.url,
                HistoryEntry.status,
                HistoryEntry.duration_ms,
                HistoryEntry.request_id,
            )
            .where(HistoryEntry.workspace_id == workspace_id)
            .order_by(HistoryEntry.id.desc())
            .limit(limit)
        )
        if search:
            statement = statement.where(
                HistoryEntry.url.icontains(search, autoescape=True)
            )
        result = await self.session.execute(statement)
        return list(result.all())

    async def prune(self, workspace_id: int, keep: int) -> None:
        """Deletes everything but the newest ``keep`` entries of the workspace."""
        boundary = (
            select(HistoryEntry.id)
            .where(HistoryEntry.workspace_id == workspace_id)
            .order_by(HistoryEntry.id.desc())
            .offset(keep)
            .limit(1)
            .scalar_subquery()
        )
        await self.session.execute(
            delete(HistoryEntry)
            .where(
                HistoryEntry.workspace_id == workspace_id, HistoryEntry.id <= boundary
            )
            .execution_options(synchronize_session=False)
        )

    async def clear(self, workspace_id: int) -> None:
        await self.session.execute(
            delete(HistoryEntry)
            .where(HistoryEntry.workspace_id == workspace_id)
            .execution_options(synchronize_session=False)
        )
