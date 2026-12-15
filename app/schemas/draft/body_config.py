from pydantic import BaseModel

from .body_mode import BodyMode
from .file_reference import FileReference
from .form_field import FormField
from .key_value import KeyValue


class BodyConfig(BaseModel):
    """The request body. Every mode keeps its own content while another is active."""

    mode: BodyMode = BodyMode.NONE
    json_text: str = ""
    text: str = ""
    text_type: str = "text/plain"
    form_data: list[FormField] = []
    urlencoded: list[KeyValue] = []
    graphql_query: str = ""
    graphql_variables: str = ""
    file: FileReference | None = None
