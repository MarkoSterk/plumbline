from typing import Any, ClassVar

from app.domain.collection_node import CollectionNode
from app.domain.folder_node import FolderNode
from app.domain.request_node import RequestNode
from app.schemas.draft import (
    AuthConfig,
    AuthType,
    BodyConfig,
    BodyMode,
    KeyValue,
    RequestDraft,
)
from app.schemas.variable import Variable

from .postman_reader import PostmanReader


class PostmanWriter:
    """Writes collections and environments in the Postman format (2.1)."""

    SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"

    _LANGUAGES: ClassVar[dict[str, str]] = {
        "application/xml": "xml",
        "text/xml": "xml",
        "text/html": "html",
        "application/javascript": "javascript",
    }

    @staticmethod
    def collection(
        node: CollectionNode, include_secrets: bool = False
    ) -> dict[str, Any]:
        return {
            "info": {
                "name": node.name,
                "description": node.description,
                "schema": PostmanWriter.SCHEMA,
            },
            "item": [PostmanWriter.item(child) for child in node.children],
            **PostmanWriter.auth(node.auth),
            "variable": PostmanWriter.variables(node.variables, include_secrets),
        }

    @staticmethod
    def item(node: FolderNode | RequestNode) -> dict[str, Any]:
        if isinstance(node, FolderNode):
            return {
                "name": node.name,
                "description": node.description,
                "item": [PostmanWriter.item(child) for child in node.children],
                **PostmanWriter.auth(node.auth),
            }
        draft = node.draft
        options = draft.options
        return {
            "name": node.name,
            "protocolProfileBehavior": {
                "followRedirects": options.follow_redirects,
                "strictSSL": options.verify_tls,
                "disableCookies": not options.use_cookies,
            },
            "request": {
                "method": draft.method,
                "header": PostmanWriter.pairs(draft.headers),
                "url": PostmanWriter.url(draft),
                "description": draft.description,
                **PostmanWriter.auth(draft.auth),
                **PostmanWriter.body(draft.body),
            },
            "response": [],
            PostmanReader.OWN_KEY: draft.model_dump(mode="json"),
        }

    @staticmethod
    def url(draft: RequestDraft) -> dict[str, Any]:
        query = "&".join(f"{p.key}={p.value}" for p in draft.params if p.enabled)
        scheme, separator, rest = draft.url.partition("://")
        if not separator:
            scheme, rest = "", draft.url
        host, _, path = rest.partition("/")
        return {
            "raw": f"{draft.url}?{query}" if query else draft.url,
            **({"protocol": scheme} if scheme else {}),
            "host": [host],
            "path": path.split("/") if path else [],
            "query": PostmanWriter.pairs(draft.params),
        }

    @staticmethod
    def pairs(rows: list[KeyValue]) -> list[dict[str, Any]]:
        return [
            {
                "key": row.key,
                "value": row.value,
                **({"description": row.description} if row.description else {}),
                **({} if row.enabled else {"disabled": True}),
            }
            for row in rows
        ]

    @staticmethod
    def auth(auth: AuthConfig) -> dict[str, Any]:
        """Nothing for inherited credentials, which the format leaves out."""
        match auth.type:
            case AuthType.INHERIT:
                return {}
            case AuthType.NONE:
                return {"auth": {"type": "noauth"}}
            case AuthType.BEARER:
                kind, values = "bearer", {"token": auth.token}
            case AuthType.BASIC:
                kind = "basic"
                values = {"username": auth.username, "password": auth.password}
            case AuthType.API_KEY:
                kind = "apikey"
                values = {
                    "key": auth.key,
                    "value": auth.value,
                    "in": auth.placement.value,
                }
        rows = [{"key": k, "value": v, "type": "string"} for k, v in values.items()]
        return {"auth": {"type": kind, kind: rows}}

    @staticmethod
    def body(body: BodyConfig) -> dict[str, Any]:
        match body.mode:
            case BodyMode.NONE:
                return {}
            case BodyMode.JSON:
                content = PostmanWriter.raw(body.json_text, "json")
            case BodyMode.TEXT:
                language = PostmanWriter._LANGUAGES.get(body.text_type, "text")
                content = PostmanWriter.raw(body.text, language)
            case BodyMode.URLENCODED:
                content = {
                    "mode": "urlencoded",
                    "urlencoded": PostmanWriter.pairs(body.urlencoded),
                }
            case BodyMode.GRAPHQL:
                content = {
                    "mode": "graphql",
                    "graphql": {
                        "query": body.graphql_query,
                        "variables": body.graphql_variables,
                    },
                }
            case BodyMode.BINARY:
                name = body.file.name if body.file else ""
                content = {"mode": "file", "file": {"src": name}}
            case BodyMode.FORM_DATA:
                rows = PostmanWriter.pairs(list(body.form_data))
                for row, field in zip(rows, body.form_data):
                    row["type"] = "file" if field.is_file else "text"
                    if field.is_file:
                        del row["value"]
                        row["src"] = [reference.name for reference in field.files]
                content = {"mode": "formdata", "formdata": rows}
        return {"body": content}

    @staticmethod
    def raw(text: str, language: str) -> dict[str, Any]:
        return {"mode": "raw", "raw": text, "options": {"raw": {"language": language}}}

    @staticmethod
    def variables(
        variables: list[Variable], include_secrets: bool
    ) -> list[dict[str, Any]]:
        """Secret values are left out unless asked for: files get shared."""
        return [
            {
                "key": variable.key,
                "value": variable.value
                if include_secrets or not variable.secret
                else "",
                "type": "secret" if variable.secret else "default",
                "enabled": variable.enabled,
                **({} if variable.enabled else {"disabled": True}),
            }
            for variable in variables
        ]

    @staticmethod
    def environment(
        name: str, variables: list[Variable], include_secrets: bool = False
    ) -> dict[str, Any]:
        return {
            "name": name,
            "values": PostmanWriter.variables(variables, include_secrets),
            "_postman_variable_scope": "environment",
        }
