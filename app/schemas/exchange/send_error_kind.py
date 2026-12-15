from enum import StrEnum


class SendErrorKind(StrEnum):
    INVALID = "invalid"
    CONNECTION = "connection"
    TLS = "tls"
    TIMEOUT = "timeout"
    PROTOCOL = "protocol"
    CANCELLED = "cancelled"
