from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.draft import AuthConfig

from .request_node import RequestNode


@dataclass
class FolderNode:
    """A folder and what is in it, in order."""

    name: str
    description: str = ""
    auth: AuthConfig = field(default_factory=AuthConfig)
    children: list[FolderNode | RequestNode] = field(default_factory=list)
