from pydantic import BaseModel

from .check_operator import CheckOperator
from .value_source import ValueSource


class Check(BaseModel):
    """An expectation about the response, evaluated after every send."""

    source: ValueSource = ValueSource.STATUS
    property: str = ""
    operator: CheckOperator = CheckOperator.EQUALS
    expected: str = ""
    enabled: bool = True
