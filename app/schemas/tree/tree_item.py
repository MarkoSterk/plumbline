from pydantic import BaseModel

from .tree_item_kind import TreeItemKind


class TreeItem(BaseModel):
    kind: TreeItemKind
    id: int
