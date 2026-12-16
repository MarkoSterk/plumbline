from typing import Any


class ResponseHeaders(dict[str, str]):
    """Response headers, found by name in any case."""

    def __init__(self, pairs: list[dict[str, str]]) -> None:
        super().__init__()
        for pair in pairs:
            name = pair["name"].lower()
            known = super().get(name)
            value = pair["value"]
            super().__setitem__(name, value if known is None else f"{known}, {value}")

    def __getitem__(self, name: str) -> str:
        return super().__getitem__(name.lower())

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and super().__contains__(name.lower())

    def get(self, name: str, default: Any = None) -> Any:
        return super().get(name.lower(), default)
