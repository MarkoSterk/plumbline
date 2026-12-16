from pydantic import BaseModel

from .captured_value import CapturedValue
from .check_result import CheckResult
from .received_response import ReceivedResponse
from .script_report import ScriptReport
from .send_error import SendError
from .sent_request import SentRequest
from .timing import Timing


class SendResult(BaseModel):
    """The outcome of one send: a response, or the error that prevented it."""

    sent: SentRequest
    response: ReceivedResponse | None = None
    error: SendError | None = None
    duration_ms: float = 0
    timing: Timing = Timing()
    unresolved: list[str] = []
    checks: list[CheckResult] = []
    tests: ScriptReport | None = None
    captured: list[CapturedValue] = []
    history_id: int | None = None
