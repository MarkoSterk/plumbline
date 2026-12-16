from pydantic import BaseModel, Field

from .auth_config import AuthConfig
from .body_config import BodyConfig
from .capture import Capture
from .check import Check
from .key_value import KeyValue
from .request_options import RequestOptions
from .script_tests import ScriptTests


class RequestDraft(BaseModel):
    """A request as it is edited, with variables still in place."""

    method: str = Field("GET", pattern=r"^[A-Za-z][A-Za-z0-9!#$%&'*+.^_`|~-]*$")
    url: str = Field("", description="Without the query, which is in ``params``.")
    params: list[KeyValue] = []
    headers: list[KeyValue] = []
    auth: AuthConfig = AuthConfig()
    body: BodyConfig = BodyConfig()
    options: RequestOptions = RequestOptions()
    checks: list[Check] = []
    captures: list[Capture] = []
    tests: ScriptTests = ScriptTests()
    description: str = ""
