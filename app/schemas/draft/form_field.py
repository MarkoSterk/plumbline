from .file_reference import FileReference
from .key_value import KeyValue


class FormField(KeyValue):
    """A multipart field: text, or files when ``is_file`` is set."""

    is_file: bool = False
    files: list[FileReference] = []
