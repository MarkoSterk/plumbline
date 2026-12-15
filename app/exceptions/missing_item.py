class MissingItem(Exception):
    """Something was looked up by an id that does not exist (any more)."""

    def __init__(self, kind: str, item_id: int) -> None:
        super().__init__(f"There is no {kind} with id {item_id}.")
