from enum import StrEnum


class AuthType(StrEnum):
    INHERIT = "inherit"
    NONE = "none"
    BEARER = "bearer"
    BASIC = "basic"
    API_KEY = "api_key"
