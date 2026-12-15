from typing import Any

from patera.database.sql import DeclarativeBaseModel
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class HistoryEntry(DeclarativeBaseModel):
    """One sent request: the draft as written and the result it got."""

    __tablename__ = "history_entries"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    created_at: Mapped[int]
    method: Mapped[str]
    url: Mapped[str]
    status: Mapped[int | None]
    duration_ms: Mapped[float] = mapped_column(default=0)
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("saved_requests.id", ondelete="SET NULL")
    )
    collection_id: Mapped[int | None] = mapped_column(
        ForeignKey("collections.id", ondelete="SET NULL")
    )
    draft: Mapped[dict[str, Any]] = mapped_column(JSON)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
