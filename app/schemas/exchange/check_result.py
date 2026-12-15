from pydantic import BaseModel


class CheckResult(BaseModel):
    label: str
    passed: bool
    actual: str = ""
