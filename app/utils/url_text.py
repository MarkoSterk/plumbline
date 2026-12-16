import re
from urllib.parse import quote

from app.schemas.draft import KeyValue


class UrlText:
    """Builds and takes apart URLs without undoing what the user typed."""

    _ESCAPE = re.compile(r"(%[0-9A-Fa-f]{2})")
    _SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")

    @staticmethod
    def encode(text: str) -> str:
        """
        Percent-encodes a query part, keeping ``%20``-style escapes and ``+`` in
        it: in a URL someone typed, ``+`` already has a meaning.
        """
        return "".join(
            piece if UrlText._ESCAPE.fullmatch(piece) else quote(piece, "/:;,@!$'()*~+")
            for piece in UrlText._ESCAPE.split(text)
        )

    @staticmethod
    def literal(value: str) -> str:
        """A value, not typed as part of a URL, whose ``+`` must arrive as one."""
        return value.replace("+", "%2B")

    @staticmethod
    def with_scheme(url: str) -> str:
        url = url.strip()
        return url if not url or UrlText._SCHEME.match(url) else f"http://{url}"

    @staticmethod
    def with_query(url: str, pairs: list[tuple[str, str]]) -> str:
        """Adds query pairs to ``url``, which may already have a query."""
        url = url.partition("#")[0]
        if not pairs:
            return url
        query = "&".join(
            f"{UrlText.encode(key)}={UrlText.encode(value)}" for key, value in pairs
        )
        if "?" not in url:
            return f"{url}?{query}"
        return f"{url}{'' if url.endswith(('?', '&')) else '&'}{query}"

    @staticmethod
    def split(url: str) -> tuple[str, list[KeyValue]]:
        """The URL without its query, and the query as rows."""
        base, _, query = url.partition("#")[0].partition("?")
        rows = []
        for pair in query.split("&") if query else []:
            key, _, value = pair.partition("=")
            rows.append(KeyValue(key=key, value=value))
        return base, rows
