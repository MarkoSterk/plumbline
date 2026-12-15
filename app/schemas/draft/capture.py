from pydantic import BaseModel

from .value_source import ValueSource
from .variable_scope_name import VariableScopeName


class Capture(BaseModel):
    """Copies a value of the response into a variable for later requests."""

    source: ValueSource = ValueSource.JSON
    property: str = ""
    variable: str = ""
    scope: VariableScopeName = VariableScopeName.ENVIRONMENT
    enabled: bool = True
