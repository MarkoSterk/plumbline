from patera.database.sql import DeclarativeBaseModel
from sqlalchemy.orm import Mapped, mapped_column


class Workspace(DeclarativeBaseModel):
    """A separate set of collections, environments, globals and history."""

    __tablename__ = "workspaces"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str]
    created_at: Mapped[int]
