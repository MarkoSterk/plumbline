from pydantic import BaseModel

from .check_result import CheckResult


class ScriptReport(BaseModel):
    """What the test code of a request found, and what it printed."""

    results: list[CheckResult] = []
    output: str = ""
