from enum import StrEnum


class BodyMode(StrEnum):
    NONE = "none"
    JSON = "json"
    TEXT = "text"
    FORM_DATA = "form_data"
    URLENCODED = "urlencoded"
    GRAPHQL = "graphql"
    BINARY = "binary"
