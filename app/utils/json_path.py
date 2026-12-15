import json
import re
from typing import Any


class JsonPath:
    """Reads values by paths such as ``data.items[0].id`` or ``$.user["full name"]``."""

    _TOKEN = re.compile(r"""\[(\d+)\]|\[(["'])(.*?)\2\]|([^.\[\]]+)""")

    @staticmethod
    def tokens(path: str) -> list[str | int]:
        found: list[str | int] = []
        for match in JsonPath._TOKEN.finditer(path.strip()):
            index, _, quoted, name = match.groups()
            if index is not None:
                found.append(int(index))
            else:
                found.append(quoted if quoted is not None else name)
        return found[1:] if found and found[0] == "$" else found

    @staticmethod
    def read(data: Any, path: str) -> Any:
        """The value at ``path``; raises LookupError when there is none."""
        for token in JsonPath.tokens(path):
            if isinstance(data, dict) and str(token) in data:
                data = data[str(token)]
            elif isinstance(data, list) and token == "length":
                data = len(data)
            elif (
                isinstance(data, list)
                and str(token).isdecimal()
                and int(token) < len(data)
            ):
                data = data[int(token)]
            else:
                raise LookupError(f"No value at {path!r}")
        return data

    @staticmethod
    def as_text(value: Any) -> str:
        """Strings as they are, everything else as JSON (true, null, 1.5, [...])."""
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False)
