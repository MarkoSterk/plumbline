import base64
import json
from typing import Any

import yaml

from .plain_yaml_loader import PlainYamlLoader


class DocumentText:
    """Reads imported files, which may be JSON or, for OpenAPI documents, YAML."""

    JSON = "JSON"
    YAML = "YAML"
    #: Aliases let a short YAML file stand for a huge value; this is the limit.
    MAX_VALUES = 1_000_000

    @staticmethod
    def parse(text: str) -> tuple[Any, str]:
        """The content and its format; raises ValueError if it is neither."""
        text = text.removeprefix("\ufeff")
        try:
            return json.loads(text), DocumentText.JSON
        except ValueError:
            pass
        try:
            content = yaml.load(text, Loader=PlainYamlLoader)
        except (yaml.YAMLError, RecursionError):
            raise ValueError("The text is neither JSON nor YAML.") from None
        if not isinstance(content, dict):
            # Almost any text is YAML, read as a single string.
            raise ValueError("The YAML is not a mapping.")  # noqa: TRY004
        try:
            return DocumentText.as_json(content, [0]), DocumentText.YAML
        except RecursionError:
            # An alias inside the value it names.
            raise ValueError("The YAML refers to itself.") from None

    @staticmethod
    def as_json(value: Any, count: list[int]) -> Any:
        """Gives YAML values the types they would have in JSON."""
        count[0] += 1
        if count[0] > DocumentText.MAX_VALUES:
            raise ValueError("The YAML holds too many values.")
        if isinstance(value, dict):
            return {
                DocumentText.key(key): DocumentText.as_json(item, count)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple, set)):
            return [DocumentText.as_json(item, count) for item in value]
        if isinstance(value, bytes):
            return base64.b64encode(value).decode("ascii")
        return value

    @staticmethod
    def key(key: Any) -> str:
        """Keys such as the status 200 in ``responses`` are numbers in YAML."""
        if isinstance(key, str):
            return key
        if isinstance(key, bool) or key is None:
            return json.dumps(key)
        return str(key)
