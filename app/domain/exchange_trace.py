import time
from typing import Any, ClassVar

from app.schemas.exchange import Timing


class ExchangeTrace:
    """Measures the phases of an exchange from the HTTP client's trace events."""

    _PHASES: ClassVar[dict[str, str]] = {
        "connect_tcp": "connect",
        "start_tls": "tls",
        "send_request_headers": "send",
        "send_request_body": "send",
        "receive_response_headers": "wait",
        "receive_response_body": "download",
    }

    def __init__(self) -> None:
        #: When the network was first used, after the client was set up.
        self.began: float | None = None
        self._open: dict[str, float] = {}
        self._totals: dict[str, float] = {}

    async def __call__(self, event: str, info: dict[str, Any]) -> None:
        _, _, rest = event.partition(".")
        step, _, stage = rest.partition(".")
        phase = self._PHASES.get(step)
        if phase is None:
            return
        if stage == "started":
            self._open[phase] = time.perf_counter()
            if self.began is None:
                self.began = self._open[phase]
        else:
            self._close(phase)

    def _close(self, phase: str) -> None:
        started = self._open.pop(phase, None)
        if started is not None:
            elapsed = (time.perf_counter() - started) * 1000
            self._totals[phase] = self._totals.get(phase, 0) + elapsed

    def timing(self) -> Timing:
        """The phases so far, with unfinished ones counted until now."""
        for phase in list(self._open):
            self._close(phase)
        return Timing(**{name: round(ms, 2) for name, ms in self._totals.items()})
