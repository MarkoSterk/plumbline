from dataclasses import dataclass, field

from app.schemas.draft import RequestOptions

from .form_part import FormPart


@dataclass
class PreparedRequest:
    """A draft with variables, credentials and body filled in, ready to send."""

    method: str
    url: str
    #: ``url`` without an API key added by the credentials.
    display_url: str
    headers: list[tuple[str, str]]
    options: RequestOptions
    content: bytes | None = None
    #: Set for multipart bodies, instead of ``content``.
    parts: list[FormPart] | None = None
    #: Lower-case names of headers that carry credentials.
    secret_headers: set[str] = field(default_factory=set)
    unresolved: list[str] = field(default_factory=list)
