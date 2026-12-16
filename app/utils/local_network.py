import asyncio
from typing import Any

import httpcore


class LocalNetwork(httpcore.AnyIOBackend):
    """
    Connects to "localhost" without the wait for its IPv6 address. On Windows a
    port nobody listens on is refused only after a while, so both addresses are
    tried at almost the same time and the first one to answer is used.
    """

    ADDRESSES = ("::1", "127.0.0.1")
    #: Seconds IPv6 is ahead, which decides when servers listen on both.
    HEAD_START = 0.01

    async def connect_tcp(
        self, host: str, port: int, *args: Any, **options: Any
    ) -> httpcore.AsyncNetworkStream:
        connect = super().connect_tcp

        async def attempt(address: str, delay: float) -> httpcore.AsyncNetworkStream:
            await asyncio.sleep(delay)
            return await connect(address, port, *args, **options)

        waiting = {
            asyncio.create_task(attempt(address, number * self.HEAD_START))
            for number, address in enumerate(self.ADDRESSES)
        }
        problem: BaseException | None = None
        winner: httpcore.AsyncNetworkStream | None = None
        try:
            while waiting and winner is None:
                done, waiting = await asyncio.wait(
                    waiting, return_when=asyncio.FIRST_COMPLETED
                )
                for task in done:
                    if task.exception() is not None:
                        problem = task.exception()
                    elif winner is None:
                        winner = task.result()
                    else:
                        await task.result().aclose()
        finally:
            for task in waiting:
                task.cancel()
            for late in await asyncio.gather(*waiting, return_exceptions=True):
                if isinstance(late, httpcore.AsyncNetworkStream):
                    await late.aclose()
        if winner is None:
            assert problem is not None
            raise problem
        return winner
