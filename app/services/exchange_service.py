import asyncio
from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.domain.exchange_places import ExchangePlaces
from app.domain.prepared_request import PreparedRequest
from app.exceptions.invalid_draft import InvalidDraft
from app.schemas.exchange import (
    CapturedValue,
    SendError,
    SendErrorKind,
    SendInput,
    SendResult,
    SentRequest,
)
from app.utils.check_evaluator import CheckEvaluator
from app.utils.response_values import ResponseValues

from .history_service import HistoryService
from .http_sender import HttpSender
from .request_composer import RequestComposer
from .variables_service import VariablesService

if TYPE_CHECKING:
    from app import App


class ExchangeService(Service["App"]):
    """Sends a draft and does everything that follows from the response."""

    composer: Inject[RequestComposer]
    sender: Inject[HttpSender]
    variables: Inject[VariablesService]
    history: Inject[HistoryService]

    def init(self) -> None:
        #: Exchanges in progress by run id, for cancelling them.
        self._running: dict[str, asyncio.Task[SendResult]] = {}

    async def send(self, data: SendInput) -> SendResult:
        places = await self.variables.places(data)
        try:
            prepared = await self.composer.prepare(data, places)
        except InvalidDraft as error:
            return SendResult(
                sent=SentRequest(method=data.draft.method, url=data.draft.url),
                error=SendError(kind=SendErrorKind.INVALID, message=str(error)),
            )

        result = await self._run(data.run_id, prepared)

        # Read again: other requests may have changed things in the meantime.
        places = await self._refreshed(data, places)
        self._check(data, places, result)
        await self._capture(data, places, result)
        collection_id = places.collection.id if places.collection else None
        result.history_id = await self.history.record(
            data, prepared, result, collection_id
        )
        return result

    async def _run(self, run_id: str, prepared: PreparedRequest) -> SendResult:
        task = asyncio.create_task(self.sender.send(prepared))
        self._running[run_id] = task
        try:
            return await task
        except asyncio.CancelledError:
            if not task.cancelled():
                # This request itself was cancelled, not only the exchange.
                task.cancel()
                raise
            return SendResult(
                sent=SentRequest(method=prepared.method, url=prepared.display_url),
                error=SendError(kind=SendErrorKind.CANCELLED, message="Cancelled."),
                unresolved=prepared.unresolved,
            )
        finally:
            self._running.pop(run_id, None)

    def cancel(self, run_id: str) -> None:
        """Stops an exchange; one that already ended is left alone."""
        task = self._running.get(run_id)
        if task is not None:
            task.cancel()

    async def _refreshed(
        self, data: SendInput, places: ExchangePlaces
    ) -> ExchangePlaces:
        self.history.history.session.expire_all()
        return await self.variables.places(data)

    def _check(
        self, data: SendInput, places: ExchangePlaces, result: SendResult
    ) -> None:
        scope = self.variables.scope(places)
        result.checks = [
            CheckEvaluator.evaluate(check, scope.resolve(check.expected), result)
            for check in data.draft.checks
            if check.enabled
        ]

    async def _capture(
        self, data: SendInput, places: ExchangePlaces, result: SendResult
    ) -> None:
        for capture in data.draft.captures:
            name = capture.variable.strip()
            if not capture.enabled or not name or result.response is None:
                continue
            captured = CapturedValue(variable=name, scope=capture.scope)
            try:
                value = ResponseValues.read(result, capture.source, capture.property)
                await self.variables.store(places, capture.scope, name, value)
                captured.value = value
            except LookupError as error:
                captured.error = str(error.args[0])
            result.captured.append(captured)
