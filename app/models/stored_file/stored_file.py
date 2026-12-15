from patera.database.sql import DeclarativeBaseModel
from sqlalchemy.orm import Mapped, mapped_column


class StoredFile(DeclarativeBaseModel):
    """A file attached to a form field or sent as a request body."""

    __tablename__ = "stored_files"
    __db_name__ = "workbench"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    digest: Mapped[str]
    name: Mapped[str]
    content_type: Mapped[str]
    size: Mapped[int]
    content: Mapped[bytes]
