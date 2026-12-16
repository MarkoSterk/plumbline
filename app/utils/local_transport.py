from typing import Any

import httpx

from .local_network import LocalNetwork


class LocalTransport(httpx.AsyncHTTPTransport):
    """The HTTP client's usual transport, with faster connections to localhost."""

    #: The URLs it is meant for: localhost and names below it.
    PATTERN = "all://*localhost"

    def __init__(self, **options: Any) -> None:
        super().__init__(**options)
        # httpx has no option for this part of its connection pool.
        self._pool._network_backend = LocalNetwork()
