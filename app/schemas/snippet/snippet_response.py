from pydantic import BaseModel


class SnippetResponse(BaseModel):
    code: str
