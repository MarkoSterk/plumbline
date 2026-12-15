import base64
import codecs

from app.schemas.exchange import BodyEncoding


class BodyText:
    """Turns response bytes into something that fits in JSON."""

    @staticmethod
    def decode(content: bytes, charset: str | None) -> tuple[str, BodyEncoding]:
        """Text in the declared charset or UTF-8, otherwise Base64."""
        if b"\x00" not in content or (charset or "").lower().startswith("utf-16"):
            for name in (charset, "utf-8"):
                try:
                    if name:
                        codecs.lookup(name)
                        return content.decode(name), BodyEncoding.TEXT
                except (LookupError, UnicodeDecodeError):
                    continue
        return base64.b64encode(content).decode("ascii"), BodyEncoding.BASE64
