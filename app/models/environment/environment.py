from typing import Any

from patera.database.sql import DeclarativeBaseModel
from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class Environment(DeclarativeBaseModel):
    """A set of variables. One row of each workspace holds its globals."""

    __tablename__ = "environments"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    name: Mapped[str]
    is_global: Mapped[bool] = mapped_column(default=False)
    variables: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
