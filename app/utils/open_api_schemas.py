import math
from typing import Any, ClassVar


class OpenApiSchemas:
    """Reads the JSON schemas of one OpenAPI document."""

    #: References inside each other are followed this deep, also without a circle.
    MAX_DEPTH = 12

    _TEXTS: ClassVar[dict[str, str]] = {
        "date-time": "2026-01-01T12:00:00Z",
        "date": "2026-01-01",
        "time": "12:00:00",
        "duration": "PT1H",
        "email": "user@example.com",
        "uuid": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
        "uri": "https://example.com",
        "hostname": "example.com",
        "ipv4": "192.0.2.1",
        "ipv6": "2001:db8::1",
    }

    def __init__(self, document: dict[str, Any]) -> None:
        self._document = document

    @staticmethod
    def mapping(value: Any) -> dict[str, Any]:
        """The value when it is an object, otherwise an empty one."""
        return value if isinstance(value, dict) else {}

    @staticmethod
    def listing(value: Any) -> list[Any]:
        return value if isinstance(value, list) else []

    def at(self, reference: Any) -> dict[str, Any]:
        """What a ``$ref`` within the document points to."""
        if not isinstance(reference, str) or not reference.startswith("#/"):
            return {}
        found: Any = self._document
        for part in reference[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            found = self.mapping(found).get(key)
        return self.mapping(found)

    def resolve(self, node: Any) -> dict[str, Any]:
        """A parameter, body or path, which may be a reference to one."""
        node = self.mapping(node)
        for _ in range(self.MAX_DEPTH):
            if "$ref" not in node:
                break
            node = self.at(node["$ref"])
        return node

    def example(self, schema: Any, seen: tuple[str, ...] = ()) -> Any:
        """A value that fits the schema; None inside a schema that uses itself."""
        opened, seen = self._open(schema, seen)
        if opened is None:
            return None
        for given in (
            opened.get("example"),
            *self.listing(opened.get("examples"))[:1],
            opened.get("const"),
            opened.get("default"),
            *self.listing(opened.get("enum")),
        ):
            # An empty default says nothing about what belongs there.
            if given not in (None, "", [], {}):
                return given
        match self._type(opened):
            case "object":
                return {
                    name: self.example(field, seen)
                    for name, field in self._properties(opened).items()
                }
            case "array":
                item = self.example(opened.get("items"), seen)
                return [] if item is None else [item]
            case "integer" | "number" as kind:
                return self._number(opened, kind == "integer")
            case "boolean":
                return False
            case "null" | "":
                return None
        return self._text(opened)

    def label(self, schema: Any) -> str:
        """The type in words, such as "integer" or "one of open, paid"."""
        opened, _ = self._open(schema, ())
        if opened is None:
            return ""
        values = self.listing(opened.get("enum"))
        if values:
            return f"one of {', '.join(str(value) for value in values)}"
        kind = self._type(opened)
        if kind == "array":
            item = self.label(opened.get("items"))
            return f"list of {item}" if item else "list"
        if self.is_file(opened):
            return "file"
        form = opened.get("format")
        if kind == "string" and isinstance(form, str):
            return form
        return kind

    def fields(
        self, schema: Any, prefix: str = "", seen: tuple[str, ...] = ()
    ) -> list[str]:
        """One line for each field, the ones of nested objects included."""
        opened, seen = self._open(schema, seen)
        if opened is None:
            return []
        if self._type(opened) == "array":
            return self.fields(opened.get("items"), f"{prefix}[]", seen)
        lines = []
        required = self.listing(opened.get("required"))
        for name, field in self._properties(opened).items():
            path = f"{prefix}.{name}" if prefix else name
            details = [self.label(field), "required" if name in required else ""]
            line = f"{path}: {', '.join(filter(None, details)) or 'any value'}"
            note = self.note(field)
            lines.append(f"{line}. {note}" if note else line)
            lines.extend(self.fields(field, path, seen))
        return lines

    def note(self, schema: Any) -> str:
        """The description, on one line."""
        opened, _ = self._open(schema, ())
        text = (opened or {}).get("description")
        return " ".join(text.split()) if isinstance(text, str) else ""

    def properties(self, schema: Any) -> dict[str, Any]:
        """The fields a request may set."""
        opened, _ = self._open(schema, ())
        return self._properties(opened or {})

    def is_file(self, schema: Any) -> bool:
        """Whether a form field takes a file, or several."""
        opened, _ = self._open(schema, ())
        if opened is None:
            return False
        if self._type(opened) == "array":
            return self.is_file(opened.get("items"))
        return self._type(opened) == "string" and (
            opened.get("format") == "binary" or "contentMediaType" in opened
        )

    def _open(
        self, schema: Any, seen: tuple[str, ...]
    ) -> tuple[dict[str, Any] | None, tuple[str, ...]]:
        """
        The schema with its references, ``allOf`` and the first choice of
        ``anyOf`` or ``oneOf`` put together, or None when it is inside itself.
        ``seen`` has the references that led here.
        """
        schema = self.mapping(schema)
        if "$ref" in schema:
            reference = str(schema["$ref"])
            if reference in seen or len(seen) >= self.MAX_DEPTH:
                return None, seen
            target, seen = self._open(self.at(reference), (*seen, reference))
            if target is None:
                return None, seen
            schema = self._merge(target, schema, "$ref")
        for part in self.listing(schema.get("allOf")):
            opened, seen = self._open(part, seen)
            schema = self._merge(opened or {}, schema, "allOf")
        for key in ("anyOf", "oneOf"):
            choices = [self.mapping(item) for item in self.listing(schema.get(key))]
            choice = next((item for item in choices if item.get("type") != "null"), None)
            if choice is not None:
                opened, seen = self._open(choice, seen)
                if opened is None:
                    return None, seen
                schema = self._merge(opened, schema, key)
        return schema, seen

    @staticmethod
    def _merge(
        base: dict[str, Any], schema: dict[str, Any], done: str
    ) -> dict[str, Any]:
        """``schema`` without the key ``done``, on top of ``base``."""
        mapping, listing = OpenApiSchemas.mapping, OpenApiSchemas.listing
        merged = {**base, **schema}
        for part in (base, schema):
            if "properties" in part:
                merged["properties"] = {
                    **mapping(base.get("properties")),
                    **mapping(schema.get("properties")),
                }
                merged["required"] = [
                    *listing(base.get("required")),
                    *listing(schema.get("required")),
                ]
        if done not in base:
            merged.pop(done, None)
        return merged

    @staticmethod
    def _type(schema: dict[str, Any]) -> str:
        kind = schema.get("type")
        if isinstance(kind, list):
            kind = next((item for item in kind if item != "null"), "null")
        if isinstance(kind, str):
            return kind
        if "properties" in schema or "additionalProperties" in schema:
            return "object"
        return "array" if "items" in schema else ""

    def _properties(self, schema: dict[str, Any]) -> dict[str, Any]:
        return {
            name: field
            for name, field in self.mapping(schema.get("properties")).items()
            if not self.resolve(field).get("readOnly")
        }

    @staticmethod
    def _number(schema: dict[str, Any], whole: bool) -> int | float:
        def bound(name: str, exclusive: str) -> tuple[float | None, bool]:
            """The limit, and whether the limit itself is not allowed."""
            limit, strict = schema.get(name), schema.get(exclusive)
            # OpenAPI 3.0 has a flag here, later versions have the limit.
            if isinstance(strict, int | float) and not isinstance(strict, bool):
                return strict, True
            return (limit if isinstance(limit, int | float) else None), strict is True

        low, above = bound("minimum", "exclusiveMinimum")
        high, below = bound("maximum", "exclusiveMaximum")
        value: float = 1
        if low is not None and (value < low or (above and value == low)):
            value = math.floor(low) + 1 if above else math.ceil(low) if whole else low
        if high is not None and (value > high or (below and value == high)):
            if not whole and low is not None:
                value = (low + high) / 2
            elif whole:
                value = math.ceil(high) - 1 if below else math.floor(high)
            else:
                value = high - 1 if below else high
        step = schema.get("multipleOf")
        if isinstance(step, int | float) and step > 0:
            value = math.ceil(value / step) * step
        return int(value) if whole else value

    @staticmethod
    def _text(schema: dict[str, Any]) -> str:
        text = OpenApiSchemas._TEXTS.get(str(schema.get("format")))
        if text is not None:
            return text
        text = "string"
        shortest, longest = schema.get("minLength"), schema.get("maxLength")
        if isinstance(shortest, int) and len(text) < shortest <= 1000:
            text = text.ljust(shortest, "x")
        return text[:longest] if isinstance(longest, int) else text
