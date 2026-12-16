from enum import StrEnum


class SharedStatus(StrEnum):
    CURRENT = "current"
    LOADED = "loaded"
    SAVED = "saved"
    FAILED = "failed"
