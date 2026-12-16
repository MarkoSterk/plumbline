from patera.database.sql import DeclarativeBaseModel
from sqlalchemy.orm import Mapped, mapped_column


class Workspace(DeclarativeBaseModel):
    """A separate set of collections, environments, globals and history."""

    __tablename__ = "workspaces"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str]
    created_at: Mapped[int]
    #: The file this workspace follows, as it is written in the settings.
    shared_file: Mapped[str | None]
    #: Fingerprints of the file and of the workspace when they last agreed.
    shared_digest: Mapped[str | None]
    shared_state: Mapped[str | None]
