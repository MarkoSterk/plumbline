from typing import Any

from patera.database.sql import DeclarativeBaseModel
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class SavedRequest(DeclarativeBaseModel):
    """A request kept in a collection. ``method`` and ``url`` mirror the draft."""

    __tablename__ = "saved_requests"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("collections.id", ondelete="CASCADE")
    )
    folder_id: Mapped[int | None] = mapped_column(
        ForeignKey("folders.id", ondelete="CASCADE")
    )
    name: Mapped[str]
    method: Mapped[str]
    url: Mapped[str] = mapped_column(default="")
    draft: Mapped[dict[str, Any]] = mapped_column(JSON)
    position: Mapped[int] = mapped_column(default=0)
    updated_at: Mapped[int]
