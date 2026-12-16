import base64
import json
from typing import Any

from .response_headers import ResponseHeaders


class TestedResponse:
    """What test code sees as ``response``."""

    def __init__(self, result: dict[str, Any]) -> None:
        response = result["response"]
        is_text = response["body_encoding"] == "text"
        body = response["body"]
        self.status: int = response["status"]
        self.reason: str = response["reason"]
        self.url: str = response["url"]
        self.headers = ResponseHeaders(response["headers"])
        self.text: str = body if is_text else ""
        self.content: bytes = body.encode() if is_text else base64.b64decode(body)
        self.size: int = response["size"]
        #: Milliseconds for the whole exchange.
        self.time: float = result["duration_ms"]

    def json(self) -> Any:
        return json.loads(self.text)
