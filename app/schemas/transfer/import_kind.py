from enum import StrEnum


class ImportKind(StrEnum):
    COLLECTION = "collection"
    ENVIRONMENT = "environment"
    REQUEST = "request"
    WORKSPACE = "workspace"
