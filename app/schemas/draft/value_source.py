from enum import StrEnum


class ValueSource(StrEnum):
    """The part of a response that a check or capture reads."""

    STATUS = "status"
    TIME = "time"
    SIZE = "size"
    HEADER = "header"
    JSON = "json"
    BODY = "body"
