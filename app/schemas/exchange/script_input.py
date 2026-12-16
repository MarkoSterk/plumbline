from pydantic import BaseModel

from .send_result import SendResult


class ScriptInput(BaseModel):
    """What the process that runs test code is given."""

    code: str
    result: SendResult
