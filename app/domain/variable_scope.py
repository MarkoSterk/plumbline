import re

from app.utils.dynamic_values import DynamicValues


class VariableScope:
    """
    Fills in ``{{name}}`` from layers of variables, the first layer winning.
    Names nothing defines stay in the text and are collected in ``unresolved``.
    """

    PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
    #: Values may use other variables; the limit ends references in a circle.
    MAX_DEPTH = 8

    def __init__(self, *layers: dict[str, str]) -> None:
        self._layers = layers
        self.unresolved: list[str] = []

    def lookup(self, name: str) -> str | None:
        for layer in self._layers:
            if name in layer:
                return layer[name]
        return DynamicValues.create(name) if name.startswith("$") else None

    def resolve(self, text: str, depth: int = 0) -> str:
        if "{{" not in text:
            return text

        def replace(match: re.Match[str]) -> str:
            name = match.group(1)
            value = self.lookup(name)
            if value is None or depth >= self.MAX_DEPTH:
                if name not in self.unresolved:
                    self.unresolved.append(name)
                return match.group(0)
            return self.resolve(value, depth + 1)

        return self.PLACEHOLDER.sub(replace, text)
