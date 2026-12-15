from pydantic import BaseModel

from .tree_item import TreeItem


class TreeMove(BaseModel):
    """Moves a folder or request; without ``before`` it goes to the end."""

    item: TreeItem
    collection_id: int
    folder_id: int | None = None
    before: TreeItem | None = None
