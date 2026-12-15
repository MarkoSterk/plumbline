from enum import StrEnum


class KeyPlacement(StrEnum):
    """Where an API key is sent."""

    HEADER = "header"
    QUERY = "query"
