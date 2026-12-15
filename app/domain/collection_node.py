from dataclasses import dataclass, field

from app.schemas.draft import AuthConfig, AuthType
from app.schemas.variable import Variable

from .folder_node import FolderNode
from .request_node import RequestNode


@dataclass
class CollectionNode:
    """A whole collection, as it is exported, imported and duplicated."""

    name: str
    description: str = ""
    auth: AuthConfig = field(default_factory=lambda: AuthConfig(type=AuthType.NONE))
    variables: list[Variable] = field(default_factory=list)
    children: list[FolderNode | RequestNode] = field(default_factory=list)
