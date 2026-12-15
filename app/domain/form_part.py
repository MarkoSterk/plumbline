from dataclasses import dataclass


@dataclass
class FormPart:
    """One part of a multipart body; ``filename`` is empty for text fields."""

    name: str
    content: bytes
    filename: str | None = None
    content_type: str | None = None
