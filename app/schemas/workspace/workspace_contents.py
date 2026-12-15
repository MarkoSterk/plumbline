from app.schemas.collection import CollectionResponse
from app.schemas.environment import EnvironmentResponse
from app.schemas.folder import FolderResponse
from app.schemas.saved_request import SavedRequestSummary

from .workspace_response import WorkspaceResponse


class WorkspaceContents(WorkspaceResponse):
    """Everything the sidebar needs, each list in display order."""

    collections: list[CollectionResponse]
    folders: list[FolderResponse]
    requests: list[SavedRequestSummary]
    environments: list[EnvironmentResponse]
