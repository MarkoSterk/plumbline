import re
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from patera import HttpStatus, Service
from patera.injectable import Inject

from app.domain.prepared_request import PreparedRequest
from app.exceptions.invalid_import import InvalidImport
from app.schemas.draft import RequestOptions
from app.utils.url_text import UrlText

from .http_sender import HttpSender

if TYPE_CHECKING:
    from app import App  # noqa: F401


class DocumentLoader(Service["App"]):
    """Fetches files that are imported by their address."""

    sender: Inject[HttpSender]

    #: Where Patera applications have their OpenAPI document.
    DEFAULT_PATH = "/openapi/specs.json"
    TIMEOUT_SECONDS = 20

    _ADDRESS = re.compile(r"(https?://\S+|[\w.-]+:\d+(/\S*)?)", re.IGNORECASE)

    @staticmethod
    def is_address(text: str) -> bool:
        """A URL, or a host with its port, and nothing else."""
        return DocumentLoader._ADDRESS.fullmatch(text.strip()) is not None

    async def load(self, address: str) -> tuple[str, str]:
        """The text and where it was in the end; raises InvalidImport."""
        url = UrlText.with_scheme(address)
        try:
            if urlsplit(url).path in ("", "/"):
                url = url.rstrip("/") + self.DEFAULT_PATH
        except ValueError:
            raise InvalidImport("This is not a valid URL.") from None
        result = await self.sender.send(
            PreparedRequest(
                method="GET",
                url=url,
                display_url=url,
                headers=[
                    ("Accept", "application/json, application/yaml;q=0.9, */*;q=0.5")
                ],
                options=RequestOptions(
                    timeout_seconds=self.TIMEOUT_SECONDS, use_cookies=False
                ),
            )
        )
        if result.error is not None:
            raise InvalidImport(result.error.message)
        response = result.response
        assert response is not None
        if response.status != HttpStatus.OK:
            raise InvalidImport(f"{url} answered with status {response.status}.")
        if response.truncated:
            raise InvalidImport("The file is too large.")
        return response.body, response.url
