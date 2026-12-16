import json
import re
from typing import Any, ClassVar
from urllib.parse import urljoin

from app.domain.collection_node import CollectionNode
from app.domain.request_node import RequestNode
from app.schemas.draft import (
    AuthConfig,
    AuthType,
    BodyConfig,
    BodyMode,
    FormField,
    KeyPlacement,
    KeyValue,
    RequestDraft,
)
from app.schemas.variable import Variable

from .open_api_schemas import OpenApiSchemas
from .postman_reader import PostmanReader


class OpenApiReader:
    """
    Turns an OpenAPI 3 document into collections, one for each group (tag) that
    its interface shows. ``address`` is where the document came from, if known.
    """

    #: The variable with the start of every URL.
    BASE_URL = "base_url"

    _METHODS = frozenset(
        ("get", "put", "post", "delete", "options", "head", "patch", "trace")
    )
    _PLACEHOLDER = re.compile(r"\{([^{}]+)\}")
    _JSON = re.compile(r"^application/([\w.+-]+\+)?json\b", re.IGNORECASE)
    #: Which kind of body to prefer when an operation accepts several.
    _BODY_ORDER: ClassVar[tuple[str, ...]] = (
        "application/json",
        "multipart/form-data",
        "application/x-www-form-urlencoded",
        "text/",
    )

    def __init__(self, document: dict[str, Any], address: str | None = None) -> None:
        self._document = document
        self._address = address
        self._schemas = OpenApiSchemas(document)
        self.warnings: list[str] = []
        info = OpenApiSchemas.mapping(document.get("info"))
        self.title = PostmanReader.name(info.get("title"), "Imported API")

    @staticmethod
    def is_document(data: Any) -> bool:
        return isinstance(data, dict) and ("openapi" in data or "swagger" in data)

    @staticmethod
    def is_supported(data: dict[str, Any]) -> bool:
        return str(data.get("openapi", "")).startswith("3.")

    def collections(self) -> list[CollectionNode]:
        groups: dict[str, CollectionNode] = {}
        for tag in PostmanReader.rows(self._document.get("tags")):
            name = PostmanReader.name(tag.get("name"), self.title)
            description = PostmanReader.description(tag.get("description"))
            groups[name] = self._collection(name, description)
        paths = OpenApiSchemas.mapping(self._document.get("paths"))
        for path, item in paths.items():
            item = self._schemas.resolve(item)
            for method, operation in item.items():
                if method.lower() in self._METHODS and isinstance(operation, dict):
                    self._add(groups, path, method.upper(), item, operation)
        filled = [group for group in groups.values() if group.children]
        self._finish(filled)
        return filled

    def _collection(self, name: str, description: str = "") -> CollectionNode:
        return CollectionNode(
            name=name,
            description=description or f"From the OpenAPI document of {self.title}.",
            auth=self._auth(self._document.get("security")),
        )

    def _add(
        self,
        groups: dict[str, CollectionNode],
        path: str,
        method: str,
        item: dict[str, Any],
        operation: dict[str, Any],
    ) -> None:
        # One with several tags is saved once, under the first.
        tags = OpenApiSchemas.listing(operation.get("tags"))
        group = PostmanReader.name(tags[0] if tags else None, self.title)
        if group not in groups:
            groups[group] = self._collection(group)
        collection = groups[group]
        name = PostmanReader.name(
            operation.get("summary") or operation.get("operationId"), f"{method} {path}"
        )
        parameters = self._parameters(item, operation)
        self._add_path_variables(collection, path, parameters)
        auth = AuthConfig()
        if "security" in operation:
            auth = self._auth(operation["security"])
        draft = RequestDraft(
            method=method,
            url=self._start(item, operation) + self._PLACEHOLDER.sub(r"{{\1}}", path),
            params=self._rows(parameters, "query"),
            headers=[*self._rows(parameters, "header"), *self._cookies(parameters)],
            auth=auth,
            description=PostmanReader.description(operation.get("description")),
        )
        if draft.description.strip() == name:
            draft.description = ""
        self._add_body(draft, name, self._schemas.resolve(operation.get("requestBody")))
        collection.children.append(RequestNode(name, draft))

    def _finish(self, collections: list[CollectionNode]) -> None:
        """Adds the variables that the requests use."""
        base = self._server(self._document.get("servers")) or self._server([{}])
        if not base:
            self.warnings.append(
                f"The document does not say where the API runs. Enter the address, for "
                f"example http://localhost:3000, as {self.BASE_URL} in the variables "
                "of each collection."
            )
        secrets: list[str] = []
        for collection in collections:
            configs = [collection.auth]
            configs += [
                node.draft.auth
                for node in collection.children
                if isinstance(node, RequestNode)
            ]
            for auth in configs:
                secrets += [
                    value.strip("{}")
                    for value in (auth.token, auth.username, auth.password, auth.value)
                    if value
                ]
            collection.variables.insert(0, Variable(key=self.BASE_URL, value=base))
        if secrets:
            # Not added without a value: an empty one would be sent as it is.
            self.warnings.append(
                "The API asks for credentials. Add these variables to an environment "
                f"or to the collections: {', '.join(dict.fromkeys(secrets))}."
            )

    def _start(self, item: dict[str, Any], operation: dict[str, Any]) -> str:
        """The base URL, unless this operation has a server of its own."""
        own = self._server(operation.get("servers") or item.get("servers"))
        return own or f"{{{{{self.BASE_URL}}}}}"

    def _server(self, servers: Any) -> str:
        """The address of the first server, or nothing when it is not complete."""
        server = next(iter(PostmanReader.rows(servers)), None)
        if server is None:
            return ""
        variables = OpenApiSchemas.mapping(server.get("variables"))

        def fill(match: re.Match[str]) -> str:
            variable = OpenApiSchemas.mapping(variables.get(match.group(1)))
            return str(variable.get("default", match.group(0)))

        url = self._PLACEHOLDER.sub(fill, str(server.get("url") or "/"))
        # Relative addresses start from where the document is.
        url = urljoin(self._address or "", url).rstrip("/")
        return url if "://" in url else ""

    def _auth(self, security: Any) -> AuthConfig:
        """The first way to sign in; its secrets become variables."""
        names = next(iter(OpenApiSchemas.mapping(self._first(security))), None)
        if names is None:
            return AuthConfig(type=AuthType.NONE)
        components = OpenApiSchemas.mapping(self._document.get("components"))
        schemes = OpenApiSchemas.mapping(components.get("securitySchemes"))
        scheme = self._schemas.resolve(schemes.get(names))
        match scheme.get("type"), str(scheme.get("scheme", "")).lower():
            case "http", "basic":
                return AuthConfig(
                    type=AuthType.BASIC,
                    username="{{username}}",
                    password="{{password}}",
                )
            case ("http", "bearer") | ("oauth2" | "openIdConnect", _):
                return AuthConfig(type=AuthType.BEARER, token="{{token}}")
            case "apiKey", _ if scheme.get("in") in ("header", "query"):
                return AuthConfig(
                    type=AuthType.API_KEY,
                    key=str(scheme.get("name", "")),
                    value="{{api_key}}",
                    placement=KeyPlacement(scheme["in"]),
                )
        warning = f"The credentials {names!r} are of a kind that was left out."
        if warning not in self.warnings:
            self.warnings.append(warning)
        return AuthConfig(type=AuthType.NONE)

    @staticmethod
    def _first(items: Any) -> Any:
        return next(iter(OpenApiSchemas.listing(items)), None)

    def _parameters(
        self, item: dict[str, Any], operation: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Those of the path and the operation, which wins for the same name."""
        found: dict[tuple[str, str], dict[str, Any]] = {}
        for source in (item, operation):
            for row in OpenApiSchemas.listing(source.get("parameters")):
                parameter = self._schemas.resolve(row)
                key = str(parameter.get("in")), str(parameter.get("name"))
                found[key] = parameter
        return list(found.values())

    def _value(self, holder: dict[str, Any]) -> Any:
        """An example for a parameter or a kind of body."""
        if holder.get("example") is not None:
            return holder["example"]
        examples = OpenApiSchemas.mapping(holder.get("examples"))
        for example in examples.values():
            value = self._schemas.resolve(example).get("value")
            if value is not None:
                return value
        return self._schemas.example(holder.get("schema"))

    def _add_path_variables(
        self,
        collection: CollectionNode,
        path: str,
        parameters: list[dict[str, Any]],
    ) -> None:
        known = {variable.key for variable in collection.variables}
        values = {
            row.get("name"): self._value(row)
            for row in parameters
            if row.get("in") == "path"
        }
        for name in self._PLACEHOLDER.findall(path):
            if name not in known:
                known.add(name)
                text = self._text(values.get(name))
                collection.variables.append(Variable(key=name, value=text))

    def _rows(self, parameters: list[dict[str, Any]], place: str) -> list[KeyValue]:
        """Rows for the query or the headers; the optional ones are turned off."""
        rows = []
        for parameter in parameters:
            if parameter.get("in") != place:
                continue
            name, value = str(parameter.get("name")), self._value(parameter)
            schema = parameter.get("schema")
            note = " ".join(PostmanReader.text(parameter.get("description")).split())
            note = note or self._schemas.note(schema)
            label = self._schemas.label(schema)
            pairs = [(name, value)]
            if place == "query" and parameter.get("explode") is not False:
                if isinstance(value, dict):
                    deep = parameter.get("style") == "deepObject"
                    pairs = [
                        (f"{name}[{key}]" if deep else key, item)
                        for key, item in value.items()
                    ]
                elif isinstance(value, list):
                    pairs = [(name, item) for item in value] or [(name, "")]
            elif isinstance(value, list):
                pairs = [(name, ",".join(self._text(item) for item in value))]
            rows += [
                KeyValue(
                    key=key,
                    value=self._text(item),
                    enabled=parameter.get("required") is True,
                    description=". ".join(filter(None, (label, note))),
                )
                for key, item in pairs
            ]
        return rows

    def _cookies(self, parameters: list[dict[str, Any]]) -> list[KeyValue]:
        """One header with all the cookies, or none."""
        rows = self._rows(parameters, "cookie")
        if not rows:
            return []
        needed = [row for row in rows if row.enabled]
        value = "; ".join(f"{row.key}={row.value}" for row in needed or rows)
        return [KeyValue(key="Cookie", value=value, enabled=bool(needed))]

    def _add_body(self, draft: RequestDraft, name: str, body: dict[str, Any]) -> None:
        content = OpenApiSchemas.mapping(body.get("content"))
        if not content:
            return
        kind = min(content, key=self._preference)
        holder = OpenApiSchemas.mapping(content[kind])
        schema = holder.get("schema")
        plain = kind.partition(";")[0].strip().lower()
        if self._JSON.match(kind):
            draft.body = BodyConfig(
                mode=BodyMode.JSON, json_text=self._json(self._value(holder))
            )
            if plain != "application/json":
                draft.headers.append(KeyValue(key="Content-Type", value=kind))
        elif plain == "multipart/form-data":
            draft.body = BodyConfig(
                mode=BodyMode.FORM_DATA, form_data=self._form(holder, name)
            )
        elif plain == "application/x-www-form-urlencoded":
            rows = [
                KeyValue(**row.model_dump(include=set(KeyValue.model_fields)))
                for row in self._form(holder, name)
            ]
            draft.body = BodyConfig(mode=BodyMode.URLENCODED, urlencoded=rows)
        elif plain.startswith("text/") or plain.endswith("xml"):
            draft.body = BodyConfig(
                mode=BodyMode.TEXT,
                text=self._text(self._value(holder)),
                text_type=kind,
            )
        else:
            draft.body = BodyConfig(mode=BodyMode.BINARY)
            if plain and "*" not in plain:
                draft.headers.append(KeyValue(key="Content-Type", value=kind))
            self.warnings.append(f"Attach the body file of {name!r}.")
        fields = self._schemas.fields(schema)
        if fields:
            # JSON has no place for notes, so the fields are explained here.
            text = "\n".join(["Body:", *(f"- {line}" for line in fields)])
            draft.description = f"{draft.description}\n\n{text}".strip()

    def _preference(self, kind: str) -> int:
        for position, start in enumerate(self._BODY_ORDER):
            if kind.lower().startswith(start) or (
                position == 0 and self._JSON.match(kind)
            ):
                return position
        return len(self._BODY_ORDER)

    def _form(self, holder: dict[str, Any], name: str) -> list[FormField]:
        values = OpenApiSchemas.mapping(self._value(holder))
        rows = []
        for key, field in self._schemas.properties(holder.get("schema")).items():
            label, note = self._schemas.label(field), self._schemas.note(field)
            row = FormField(key=key, description=". ".join(filter(None, (label, note))))
            if self._schemas.is_file(field):
                row.is_file = True
                rows.append(row)
                self.warnings.append(f"Attach the file for {key!r} in {name!r}.")
                continue
            value = values.get(key)
            for item in value if isinstance(value, list) and value else [value]:
                rows.append(row.model_copy(update={"value": self._text(item)}))
        return rows

    @staticmethod
    def _text(value: Any) -> str:
        if value is None:
            return ""
        return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)

    @staticmethod
    def _json(value: Any) -> str:
        if isinstance(value, str):
            try:
                json.loads(value)
                return value  # Examples may hold the JSON as text.
            except ValueError:
                pass
        return json.dumps(value, indent=2, ensure_ascii=False)
