from typing import Any

from patera.database.sql import DeclarativeBaseModel
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class Collection(DeclarativeBaseModel):
    """A named set of folders and saved requests."""

    __tablename__ = "collections"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    name: Mapped[str]
    description: Mapped[str] = mapped_column(default="")
    auth: Mapped[dict[str, Any]] = mapped_column(JSON)
    variables: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    position: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[int]
