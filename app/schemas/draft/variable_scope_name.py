from enum import StrEnum


class VariableScopeName(StrEnum):
    ENVIRONMENT = "environment"
    COLLECTION = "collection"
    GLOBAL = "global"
