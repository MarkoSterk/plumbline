import json

from app.schemas.draft import ValueSource
from app.schemas.exchange import BodyEncoding, SendResult

from .json_path import JsonPath


class ResponseValues:
    """Reads what checks and captures refer to."""

    @staticmethod
    def read(result: SendResult, source: ValueSource, name: str) -> str:
        """The value as text; raises LookupError when the response has none."""
        response = result.response
        if response is None:
            raise LookupError("There is no response")
        match source:
            case ValueSource.STATUS:
                return str(response.status)
            case ValueSource.TIME:
                return f"{result.duration_ms:g}"
            case ValueSource.SIZE:
                return str(response.size)
            case ValueSource.HEADER:
                values = [
                    header.value
                    for header in response.headers
                    if header.name.lower() == name.strip().lower()
                ]
                if not values:
                    raise LookupError(f"No header {name!r}")
                return ", ".join(values)
            case ValueSource.BODY:
                if response.body_encoding is not BodyEncoding.TEXT:
                    raise LookupError("The body is not text")
                return response.body
            case ValueSource.JSON:
                try:
                    data = json.loads(response.body)
                except ValueError:
                    raise LookupError("The body is not JSON") from None
                return JsonPath.as_text(JsonPath.read(data, name))
