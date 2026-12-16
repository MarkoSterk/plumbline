import base64
import json
from typing import TYPE_CHECKING
from urllib.parse import quote_plus

from patera import MediaType, Service
from patera.injectable import Inject

from app.domain.exchange_places import ExchangePlaces
from app.domain.form_part import FormPart
from app.domain.prepared_request import PreparedRequest
from app.domain.variable_scope import VariableScope
from app.exceptions.invalid_draft import InvalidDraft
from app.repositories.folders_repository import FoldersRepository
from app.schemas.draft import (
    AuthConfig,
    AuthType,
    BodyConfig,
    BodyMode,
    KeyPlacement,
    KeyValue,
)
from app.schemas.exchange import ExchangeContext
from app.utils.url_text import UrlText

from .files_service import FilesService
from .variables_service import VariablesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class RequestComposer(Service["App"]):
    """Turns a draft into the request that goes out."""

    files: Inject[FilesService]
    folders: Inject[FoldersRepository]
    variables: Inject[VariablesService]

    async def prepare(
        self, context: ExchangeContext, places: ExchangePlaces
    ) -> PreparedRequest:
        """Raises InvalidDraft when something needed is missing or malformed."""
        draft = context.draft
        scope = self.variables.scope(places)
        url = UrlText.with_scheme(scope.resolve(draft.url))
        if not url:
            raise InvalidDraft("Enter a URL first.")
        url = UrlText.with_query(url, self.query_pairs(draft.params, scope))

        prepared = PreparedRequest(
            method=draft.method.upper(),
            url=url,
            display_url=url,
            headers=self.pairs(draft.headers, scope),
            options=draft.options,
        )
        auth = await self.effective_auth(draft.auth, context, places)
        self._add_auth(prepared, auth, scope)
        await self._add_body(prepared, draft.body, scope)
        prepared.unresolved = scope.unresolved
        return prepared

    @staticmethod
    def pairs(rows: list[KeyValue], scope: VariableScope) -> list[tuple[str, str]]:
        """The enabled rows with a name, variables filled in."""
        return [
            (scope.resolve(row.key).strip(), scope.resolve(row.value))
            for row in rows
            if row.enabled and row.key.strip()
        ]

    @staticmethod
    def query_pairs(
        rows: list[KeyValue], scope: VariableScope
    ) -> list[tuple[str, str]]:
        """Like ``pairs``, with a ``+`` from a variable kept apart from a typed one."""

        def fill(text: str) -> str:
            return scope.PLACEHOLDER.sub(
                lambda match: UrlText.literal(scope.resolve(match.group())), text
            )

        return [
            (fill(row.key).strip(), fill(row.value))
            for row in rows
            if row.enabled and row.key.strip()
        ]

    async def effective_auth(
        self, auth: AuthConfig, context: ExchangeContext, places: ExchangePlaces
    ) -> AuthConfig:
        """Follows "inherit" up through the folders to the collection."""
        folder_id = context.folder_id
        while auth.type is AuthType.INHERIT and folder_id is not None:
            folder = await self.folders.get(folder_id)
            if folder is None:
                break
            auth = AuthConfig.model_validate(folder.auth)
            folder_id = folder.parent_id
        if auth.type is AuthType.INHERIT and places.collection is not None:
            auth = AuthConfig.model_validate(places.collection.auth)
        return auth

    @staticmethod
    def _has_header(prepared: PreparedRequest, name: str) -> bool:
        return any(key.lower() == name.lower() for key, _ in prepared.headers)

    def _add_auth(
        self, prepared: PreparedRequest, auth: AuthConfig, scope: VariableScope
    ) -> None:
        prepared.secret_headers |= {"authorization", "proxy-authorization", "cookie"}
        match auth.type:
            case AuthType.BEARER:
                name, value = "Authorization", f"Bearer {scope.resolve(auth.token)}"
            case AuthType.BASIC:
                pair = f"{scope.resolve(auth.username)}:{scope.resolve(auth.password)}"
                encoded = base64.b64encode(pair.encode()).decode("ascii")
                name, value = "Authorization", f"Basic {encoded}"
            case AuthType.API_KEY:
                name = scope.resolve(auth.key).strip()
                value = scope.resolve(auth.value)
                if not name:
                    raise InvalidDraft("Name the header or parameter of the API key.")
                if auth.placement is KeyPlacement.QUERY:
                    prepared.url = UrlText.with_query(
                        prepared.url, [(UrlText.literal(name), UrlText.literal(value))]
                    )
                    return
            case _:
                return
        prepared.secret_headers.add(name.lower())
        # A header typed into the request wins over the credentials.
        if not self._has_header(prepared, name):
            prepared.headers.append((name, value))

    async def _add_body(
        self, prepared: PreparedRequest, body: BodyConfig, scope: VariableScope
    ) -> None:
        content_type: str | None = None
        match body.mode:
            case BodyMode.NONE:
                return
            case BodyMode.JSON:
                prepared.content = scope.resolve(body.json_text).encode()
                content_type = MediaType.APPLICATION_JSON.value
            case BodyMode.TEXT:
                prepared.content = scope.resolve(body.text).encode()
                content_type = body.text_type
            case BodyMode.URLENCODED:
                prepared.content = "&".join(
                    f"{quote_plus(key)}={quote_plus(value)}"
                    for key, value in self.pairs(body.urlencoded, scope)
                ).encode()
                content_type = MediaType.APPLICATION_X_WWW_FORM_URLENCODED.value
            case BodyMode.GRAPHQL:
                prepared.content = self._graphql(body, scope)
                content_type = MediaType.APPLICATION_JSON.value
            case BodyMode.BINARY:
                if body.file is None:
                    raise InvalidDraft("Choose the file to send as the body.")
                stored = await self.files.load(body.file)
                prepared.content = stored.content
                content_type = stored.content_type
            case BodyMode.FORM_DATA:
                prepared.parts = await self._form_parts(body, scope)
                # The client adds the header, with the boundary it chose.
                prepared.headers = [
                    (key, value)
                    for key, value in prepared.headers
                    if key.lower() != "content-type"
                ]
                return
        if content_type and not self._has_header(prepared, "Content-Type"):
            prepared.headers.append(("Content-Type", content_type))

    @staticmethod
    def _graphql(body: BodyConfig, scope: VariableScope) -> bytes:
        variables_text = scope.resolve(body.graphql_variables).strip()
        try:
            variables = json.loads(variables_text) if variables_text else {}
        except ValueError as error:
            raise InvalidDraft(
                f"The GraphQL variables are not valid JSON: {error}"
            ) from None
        payload = {"query": scope.resolve(body.graphql_query), "variables": variables}
        return json.dumps(payload, ensure_ascii=False).encode()

    async def _form_parts(
        self, body: BodyConfig, scope: VariableScope
    ) -> list[FormPart]:
        parts: list[FormPart] = []
        for row in body.form_data:
            name = scope.resolve(row.key).strip()
            if not row.enabled or not name:
                continue
            if not row.is_file:
                parts.append(FormPart(name, scope.resolve(row.value).encode()))
                continue
            for reference in row.files:
                stored = await self.files.load(reference)
                parts.append(
                    FormPart(name, stored.content, stored.name, stored.content_type)
                )
        return parts
