from dataclasses import dataclass, field

from app.schemas.variable import Variable

from .collection_node import CollectionNode
from .environment_node import EnvironmentNode


@dataclass
class WorkspaceNode:
    """A whole workspace, apart from the database."""

    name: str = ""
    collections: list[CollectionNode] = field(default_factory=list)
    environments: list[EnvironmentNode] = field(default_factory=list)
    globals: list[Variable] = field(default_factory=list)
