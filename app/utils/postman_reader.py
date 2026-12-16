import json
import re
from typing import Any, ClassVar

from app.domain.collection_node import CollectionNode
from app.domain.folder_node import FolderNode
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
    RequestOptions,
)
from app.schemas.variable import Variable

from .url_text import UrlText


class PostmanReader:
    """Reads collection files in the Postman format, versions 2.0 and 2.1."""

    #: Where exports of this application keep what the format has no place for.
    OWN_KEY = "x-plumbline"

    _TEXT_TYPES: ClassVar[dict[str, str]] = {
        "text": "text/plain",
        "xml": "application/xml",
        "html": "text/html",
        "javascript": "application/javascript",
    }

    @staticmethod
    def is_collection(data: Any) -> bool:
        return (
            isinstance(data, dict)
            and isinstance(data.get("info"), dict)
            and isinstance(data.get("item"), list)
        )

    @staticmethod
    def collection(data: dict[str, Any]) -> tuple[CollectionNode, list[str]]:
        warnings: list[str] = []
        info = data["info"]
        if data.get("event"):
            warnings.append("Scripts of the collection were left out.")
        auth = PostmanReader.auth(data.get("auth"), "the collection", warnings)
        if auth.type is AuthType.INHERIT:
            auth = AuthConfig(type=AuthType.NONE)
        node = CollectionNode(
            name=PostmanReader.name(info.get("name"), "Imported collection"),
            description=PostmanReader.description(info.get("description")),
            auth=auth,
            variables=PostmanReader.variables(data.get("variable")),
            children=PostmanReader.items(data["item"], warnings),
        )
        return node, warnings

    @staticmethod
    def items(items: Any, warnings: list[str]) -> list[FolderNode | RequestNode]:
        nodes: list[FolderNode | RequestNode] = []
        for item in PostmanReader.rows(items):
            name = PostmanReader.name(item.get("name"), "Untitled")
            if item.get("event"):
                warnings.append(f"Scripts of {name!r} were left out.")
            if isinstance(item.get("item"), list):
                nodes.append(
                    FolderNode(
                        name=name,
                        description=PostmanReader.description(item.get("description")),
                        auth=PostmanReader.auth(item.get("auth"), name, warnings),
                        children=PostmanReader.items(item["item"], warnings),
                    )
                )
            elif "request" in item:
                nodes.append(
                    RequestNode(name, PostmanReader.draft(item, name, warnings))
                )
        return nodes

    @staticmethod
    def draft(item: dict[str, Any], name: str, warnings: list[str]) -> RequestDraft:
        own = item.get(PostmanReader.OWN_KEY)
        if isinstance(own, dict):
            return RequestDraft.model_validate(own)

        request = item["request"]
        if isinstance(request, str):
            request = {"url": request}
        if not isinstance(request, dict):
            request = {}
        url, params = PostmanReader.url(request.get("url"))
        behavior = item.get("protocolProfileBehavior")
        behavior = behavior if isinstance(behavior, dict) else {}
        return RequestDraft(
            method=request.get("method") or "GET",
            url=url,
            params=params,
            headers=PostmanReader.headers(request.get("header")),
            auth=PostmanReader.auth(request.get("auth"), name, warnings),
            body=PostmanReader.body(request.get("body"), name, warnings),
            options=RequestOptions(
                follow_redirects=behavior.get("followRedirects") is not False,
                verify_tls=behavior.get("strictSSL") is not False,
                use_cookies=behavior.get("disableCookies") is not True,
            ),
            description=PostmanReader.description(request.get("description")),
        )

    @staticmethod
    def url(url: Any) -> tuple[str, list[KeyValue]]:
        if isinstance(url, str):
            return UrlText.split(url)
        if not isinstance(url, dict):
            return "", []
        raw = url.get("raw")
        if not isinstance(raw, str):
            raw = PostmanReader.joined_url(url)
        base, params = UrlText.split(raw)
        if isinstance(url.get("query"), list):
            # These rows also have the ones that are turned off.
            params = PostmanReader.pairs(url["query"])
        for variable in PostmanReader.rows(url.get("variable")):
            key, value = variable.get("key"), PostmanReader.text(variable.get("value"))
            if key and value:
                base = re.sub(
                    rf"/:{re.escape(str(key))}(?=/|$)",
                    lambda _, value=value: f"/{value}",
                    base,
                )
        return base, params

    @staticmethod
    def joined_url(url: dict[str, Any]) -> str:
        host, path = url.get("host") or "", url.get("path") or ""
        host = ".".join(map(str, host)) if isinstance(host, list) else str(host)
        path = "/".join(map(str, path)) if isinstance(path, list) else str(path)
        protocol = f"{url['protocol']}://" if url.get("protocol") else ""
        port = f":{url['port']}" if url.get("port") else ""
        return f"{protocol}{host}{port}" + (f"/{path.lstrip('/')}" if path else "")

    @staticmethod
    def headers(header: Any) -> list[KeyValue]:
        if isinstance(header, str):
            lines = [line.partition(":") for line in header.splitlines() if line]
            return [KeyValue(key=k.strip(), value=v.strip()) for k, _, v in lines]
        return PostmanReader.pairs(header)

    @staticmethod
    def auth(auth: Any, place: str, warnings: list[str]) -> AuthConfig:
        if not isinstance(auth, dict):
            return AuthConfig()
        kind = auth.get("type")
        values = PostmanReader.auth_values(auth.get(str(kind)))
        match kind:
            case "noauth" | None:
                return AuthConfig(type=AuthType.NONE)
            case "bearer":
                return AuthConfig(type=AuthType.BEARER, token=values.get("token", ""))
            case "basic":
                return AuthConfig(
                    type=AuthType.BASIC,
                    username=values.get("username", ""),
                    password=values.get("password", ""),
                )
            case "apikey":
                return AuthConfig(
                    type=AuthType.API_KEY,
                    key=values.get("key", ""),
                    value=values.get("value", ""),
                    placement=KeyPlacement.QUERY
                    if values.get("in") == "query"
                    else KeyPlacement.HEADER,
                )
        warnings.append(f"Authorization of type {kind!r} in {place!r} was left out.")
        return AuthConfig(type=AuthType.NONE)

    @staticmethod
    def auth_values(values: Any) -> dict[str, str]:
        """Version 2.1 lists key and value; version 2.0 has an object."""
        if isinstance(values, dict):
            return {key: PostmanReader.text(value) for key, value in values.items()}
        return {
            str(row.get("key")): PostmanReader.text(row.get("value"))
            for row in PostmanReader.rows(values)
        }

    @staticmethod
    def body(body: Any, name: str, warnings: list[str]) -> BodyConfig:
        if not isinstance(body, dict) or body.get("disabled"):
            return BodyConfig()
        match body.get("mode"):
            case "raw":
                text = PostmanReader.text(body.get("raw"))
                options = body.get("options")
                raw = options.get("raw") if isinstance(options, dict) else None
                language = raw.get("language") if isinstance(raw, dict) else None
                if language == "json" or (
                    language is None and text.lstrip().startswith(("{", "["))
                ):
                    return BodyConfig(mode=BodyMode.JSON, json_text=text)
                return BodyConfig(
                    mode=BodyMode.TEXT,
                    text=text,
                    text_type=PostmanReader._TEXT_TYPES.get(
                        str(language), "text/plain"
                    ),
                )
            case "urlencoded":
                return BodyConfig(
                    mode=BodyMode.URLENCODED,
                    urlencoded=PostmanReader.pairs(body.get("urlencoded")),
                )
            case "formdata":
                return BodyConfig(
                    mode=BodyMode.FORM_DATA,
                    form_data=PostmanReader.form(body.get("formdata"), name, warnings),
                )
            case "graphql":
                graphql = body.get("graphql")
                graphql = graphql if isinstance(graphql, dict) else {}
                return BodyConfig(
                    mode=BodyMode.GRAPHQL,
                    graphql_query=PostmanReader.text(graphql.get("query")),
                    graphql_variables=PostmanReader.text(graphql.get("variables")),
                )
            case "file":
                warnings.append(f"Attach the body file of {name!r} again.")
                return BodyConfig(mode=BodyMode.BINARY)
        return BodyConfig()

    @staticmethod
    def form(rows: Any, name: str, warnings: list[str]) -> list[FormField]:
        fields = []
        for row, pair in zip(PostmanReader.rows(rows), PostmanReader.pairs(rows)):
            is_file = row.get("type") == "file"
            if is_file:
                warnings.append(f"Attach the file for {pair.key!r} in {name!r} again.")
                pair.value = ""
            fields.append(FormField(**pair.model_dump(), is_file=is_file))
        return fields

    @staticmethod
    def pairs(rows: Any) -> list[KeyValue]:
        return [
            KeyValue(
                key=PostmanReader.text(row.get("key")),
                value=PostmanReader.text(row.get("value")),
                enabled=not row.get("disabled"),
                description=PostmanReader.description(row.get("description")),
            )
            for row in PostmanReader.rows(rows)
        ]

    @staticmethod
    def variables(rows: Any) -> list[Variable]:
        return [
            Variable(
                key=PostmanReader.text(row.get("key") or row.get("id")),
                value=PostmanReader.text(row.get("value")),
                enabled=not row.get("disabled") and row.get("enabled") is not False,
                secret=row.get("type") == "secret",
            )
            for row in PostmanReader.rows(rows)
        ]

    @staticmethod
    def rows(rows: Any) -> list[dict[str, Any]]:
        if not isinstance(rows, list):
            return []
        return [row for row in rows if isinstance(row, dict)]

    @staticmethod
    def name(value: Any, default: str) -> str:
        return (PostmanReader.text(value).strip() or default)[:200]

    @staticmethod
    def description(value: Any) -> str:
        if isinstance(value, dict):
            value = value.get("content")
        return PostmanReader.text(value)

    @staticmethod
    def text(value: Any) -> str:
        if value is None:
            return ""
        return value if isinstance(value, str) else json.dumps(value)
