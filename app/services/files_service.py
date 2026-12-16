import hashlib
from typing import TYPE_CHECKING

from patera import MediaType, Service, UploadedFile
from patera.injectable import Inject

from app.exceptions.invalid_draft import InvalidDraft
from app.models import StoredFile
from app.repositories.files_repository import FilesRepository
from app.schemas.draft import FileReference

if TYPE_CHECKING:
    from app import App  # noqa: F401


class FilesService(Service["App"]):
    """Keeps the files that requests send, so saved requests can be repeated."""

    files: Inject[FilesRepository]

    async def keep(self, upload: UploadedFile) -> StoredFile:
        upload.seek(0)
        content = upload.read()
        name = upload.filename or "file"
        digest = hashlib.sha256(content).hexdigest()
        known = await self.files.same_file(digest, name)
        if known is not None:
            return known
        return await self.files.create_and_flush(
            digest=digest,
            name=name,
            content_type=upload.content_type
            or MediaType.APPLICATION_OCTET_STREAM.value,
            size=len(content),
            content=content,
        )

    async def load(self, reference: FileReference) -> StoredFile:
        stored = await self.files.get(reference.id)
        if stored is None:
            raise InvalidDraft(f"Attach the file {reference.name!r} again.")
        return stored

    async def is_kept(self, reference: FileReference) -> bool:
        stored = await self.files.get(reference.id)
        return stored is not None and stored.name == reference.name
