from typing import TYPE_CHECKING

from patera.database.sql import Repository

from app.models import StoredFile

if TYPE_CHECKING:
    from app import App  # noqa: F401


class FilesRepository(Repository[StoredFile, "App"]):
    model = StoredFile

    async def same_file(self, digest: str, name: str) -> StoredFile | None:
        return await self.query.filter_by(digest=digest, name=name).first()
