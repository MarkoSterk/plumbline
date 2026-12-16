from enum import StrEnum


class ScriptLanguage(StrEnum):
    """Python runs on this computer, JavaScript in a sandbox in the window."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
