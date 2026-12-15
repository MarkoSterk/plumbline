import random
import time
import uuid
from datetime import UTC, datetime


class DynamicValues:
    """Variables with a new value on every use, such as ``{{$uuid}}``."""

    @staticmethod
    def create(name: str) -> str | None:
        match name:
            case "$uuid" | "$guid" | "$randomUUID":
                return str(uuid.uuid4())
            case "$timestamp":
                return str(int(time.time()))
            case "$isoTimestamp":
                now = datetime.now(UTC).isoformat(timespec="milliseconds")
                return now.replace("+00:00", "Z")
            case "$randomInt":
                return str(random.randint(0, 1000))
            case _:
                return None
