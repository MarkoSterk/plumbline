from dataclasses import dataclass

from app.models import Collection, Environment


@dataclass
class ExchangePlaces:
    """Where a request's variables live; each place is optional but the globals."""

    globals: Environment
    environment: Environment | None = None
    collection: Collection | None = None
