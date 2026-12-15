from app.schemas.exchange import ExchangeContext

from .snippet_language import SnippetLanguage


class SnippetInput(ExchangeContext):
    language: SnippetLanguage
