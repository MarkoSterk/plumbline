import time


class Clock:
    @staticmethod
    def now_ms() -> int:
        """The current time in milliseconds since 1970."""
        return int(time.time() * 1000)
