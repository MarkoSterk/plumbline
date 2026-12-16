from enum import StrEnum


class ImportKind(StrEnum):
    API = "api"
    COLLECTION = "collection"
    ENVIRONMENT = "environment"
    REQUEST = "request"
    WORKSPACE = "workspace"
