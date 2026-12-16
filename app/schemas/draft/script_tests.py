from pydantic import BaseModel

from .script_language import ScriptLanguage


class ScriptTests(BaseModel):
    """Code that looks at the response after every send. Each language keeps its own."""

    language: ScriptLanguage = ScriptLanguage.PYTHON
    python: str = ""
    javascript: str = ""
    enabled: bool = True
