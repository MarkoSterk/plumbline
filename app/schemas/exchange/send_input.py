from pydantic import Field

from .exchange_context import ExchangeContext


class SendInput(ExchangeContext):
    run_id: str = Field(
        min_length=8, max_length=64, description="Chosen by the client, to cancel with."
    )
    request_id: int | None = None
