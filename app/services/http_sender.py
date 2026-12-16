import asyncio
import ssl
import time
from http.cookiejar import CookieJar
from typing import TYPE_CHECKING

import httpx
from patera import Service

from app.domain.exchange_trace import ExchangeTrace
from app.domain.prepared_request import PreparedRequest
from app.schemas.cookie import CookieResponse
from app.schemas.exchange import (
    HeaderPair,
    ReceivedResponse,
    RedirectHop,
    SendError,
    SendErrorKind,
    SendResult,
    SentRequest,
)
from app.utils.body_text import BodyText
from app.utils.local_transport import LocalTransport

from .http_sender_config import HttpSenderConfig

if TYPE_CHECKING:
    from app import App  # noqa: F401


class HttpSender(Service["App", HttpSenderConfig]):
    """Sends prepared requests. Cookies are kept until the application stops."""

    #: How much of a request body the result repeats.
    SENT_BODY_LIMIT = 100_000

    def init(self) -> None:
        self._cookies = CookieJar()
        self._verified: ssl.SSLContext | None = None

    async def send(self, prepared: PreparedRequest) -> SendResult:
        """Never raises for a failed exchange; the result says what went wrong."""
        result = SendResult(
            sent=SentRequest(method=prepared.method, url=prepared.display_url),
            unresolved=prepared.unresolved,
        )
        trace = ExchangeTrace()
        started = time.perf_counter()
        try:
            async with self._client(prepared) as client:
                request = self._build(client, prepared, trace)
                self._describe_sent(result.sent, request, prepared)
                started = time.perf_counter()
                await self._exchange(client, request, prepared, result)
        except TimeoutError:
            limit = prepared.options.timeout_seconds
            result.error = SendError(
                kind=SendErrorKind.TIMEOUT,
                message=f"No response within {limit:g} seconds.",
            )
        except (httpx.HTTPError, httpx.InvalidURL, ValueError) as error:
            result.error = self._explain(error, prepared)
        elapsed = time.perf_counter() - (trace.began or started)
        result.duration_ms = round(elapsed * 1000, 2)
        result.timing = trace.timing()
        return result

    def _client(self, prepared: PreparedRequest) -> httpx.AsyncClient:
        options = prepared.options
        verify = self._verified_context() if options.verify_tls else False
        return httpx.AsyncClient(
            cookies=self._cookies if options.use_cookies else CookieJar(),
            verify=verify,
            mounts={LocalTransport.PATTERN: LocalTransport(verify=verify)},
            follow_redirects=options.follow_redirects,
            trust_env=self.configs.USE_SYSTEM_PROXY,
            headers={"User-Agent": self.configs.USER_AGENT},
            timeout=None,
        )

    def _verified_context(self) -> ssl.SSLContext:
        if self._verified is None:
            self._verified = httpx.create_ssl_context()
        return self._verified

    @staticmethod
    def _build(
        client: httpx.AsyncClient, prepared: PreparedRequest, trace: ExchangeTrace
    ) -> httpx.Request:
        files = None
        if prepared.parts is not None:
            files = [
                (
                    part.name,
                    (part.filename, part.content, part.content_type)
                    if part.content_type
                    else (part.filename, part.content),
                )
                for part in prepared.parts
            ]
        return client.build_request(
            prepared.method,
            prepared.url,
            headers=httpx.Headers(prepared.headers, encoding="utf-8"),
            content=prepared.content,
            files=files,
            extensions={"trace": trace},
        )

    def _describe_sent(
        self, sent: SentRequest, request: httpx.Request, prepared: PreparedRequest
    ) -> None:
        sent.headers = self._header_pairs(request.headers)
        if prepared.parts is not None:
            sent.body = "\n".join(
                f"{part.name}: "
                + (
                    f"[file {part.filename}, {len(part.content)} bytes]"
                    if part.filename
                    else part.content.decode(errors="replace")
                )
                for part in prepared.parts
            )
        elif prepared.content:
            try:
                sent.body = prepared.content.decode()[: self.SENT_BODY_LIMIT]
            except UnicodeDecodeError:
                sent.body = f"[{len(prepared.content)} bytes]"

    @staticmethod
    def _header_pairs(headers: httpx.Headers) -> list[HeaderPair]:
        return [
            HeaderPair(
                name=name.decode("latin-1"), value=value.decode("utf-8", "replace")
            )
            for name, value in headers.raw
        ]

    async def _exchange(
        self,
        client: httpx.AsyncClient,
        request: httpx.Request,
        prepared: PreparedRequest,
        result: SendResult,
    ) -> None:
        response: httpx.Response | None = None
        content = bytearray()
        truncated = False
        try:
            async with asyncio.timeout(prepared.options.timeout_seconds or None):
                response = await client.send(request, stream=True)
                async for chunk in response.aiter_bytes():
                    content += chunk
                    if len(content) > self.configs.MAX_RESPONSE_BYTES:
                        del content[self.configs.MAX_RESPONSE_BYTES :]
                        truncated = True
                        break
        except TimeoutError:
            # An endless stream still shows what arrived before the limit.
            if response is None:
                raise
            truncated = True
        finally:
            if response is not None:
                await response.aclose()

        body, encoding = BodyText.decode(bytes(content), response.charset_encoding)
        result.response = ReceivedResponse(
            status=response.status_code,
            reason=response.reason_phrase,
            http_version=response.http_version,
            url=prepared.display_url if not response.history else str(response.url),
            headers=self._header_pairs(response.headers),
            content_type=response.headers.get("content-type", ""),
            body=body,
            body_encoding=encoding,
            size=len(content),
            wire_size=response.num_bytes_downloaded,
            truncated=truncated,
            redirects=[
                RedirectHop(status=hop.status_code, url=str(hop.url))
                for hop in response.history
            ],
        )

    @staticmethod
    def _explain(error: Exception, prepared: PreparedRequest) -> SendError:
        detail = str(error)
        try:
            url = httpx.URL(prepared.url)
            port = url.port or (443 if url.scheme == "https" else 80)
            target = f"{url.host}:{port}"
        except httpx.InvalidURL:
            target = prepared.display_url
        match error:
            case httpx.ConnectError() if "SSL" in detail or "CERTIFICATE" in detail:
                kind = SendErrorKind.TLS
                message = f"Could not set up a secure connection to {target}."
            case httpx.ConnectError():
                kind = SendErrorKind.CONNECTION
                message = f"Could not connect to {target}. Is the server running?"
            case httpx.UnsupportedProtocol() | httpx.InvalidURL():
                kind = SendErrorKind.INVALID
                message = "This is not a valid http:// or https:// URL."
            case httpx.TooManyRedirects():
                kind = SendErrorKind.PROTOCOL
                message = "The server keeps redirecting."
            case httpx.LocalProtocolError() | ValueError():
                kind = SendErrorKind.INVALID
                message = "The request contains something HTTP does not allow."
            case httpx.DecodingError():
                kind = SendErrorKind.PROTOCOL
                message = "The response body does not match its Content-Encoding."
            case _:
                kind = SendErrorKind.PROTOCOL
                message = f"{target} closed the connection without a full response."
        return SendError(kind=kind, message=message, detail=detail)

    def cookies(self) -> list[CookieResponse]:
        return [
            CookieResponse(
                domain=cookie.domain.removesuffix(".local")
                if cookie.domain == "localhost.local"
                else cookie.domain,
                path=cookie.path,
                name=cookie.name,
                value=cookie.value or "",
                expires=cookie.expires,
            )
            for cookie in self._cookies
        ]

    def clear_cookies(self) -> None:
        self._cookies.clear()
