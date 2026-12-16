import json
import shlex
from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.domain.prepared_request import PreparedRequest
from app.schemas.snippet import SnippetInput, SnippetLanguage

from .request_composer import RequestComposer
from .variables_service import VariablesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class SnippetsService(Service["App"]):
    """Writes a request as code, with variables filled in."""

    composer: Inject[RequestComposer]
    variables: Inject[VariablesService]

    async def write(self, data: SnippetInput) -> str:
        places = await self.variables.places(data)
        prepared = await self.composer.prepare(data, places)
        match data.language:
            case SnippetLanguage.CURL:
                return self.curl(prepared)
            case SnippetLanguage.PYTHON:
                return self.python(prepared)
            case SnippetLanguage.JAVASCRIPT:
                return self.javascript(prepared)

    @staticmethod
    def body_text(prepared: PreparedRequest) -> str | None:
        """The body as text, or None when it is absent or binary."""
        if prepared.content is None:
            return None
        try:
            return prepared.content.decode()
        except UnicodeDecodeError:
            return None

    @staticmethod
    def curl(prepared: PreparedRequest) -> str:
        has_body = prepared.content is not None or prepared.parts is not None
        first = ["curl"]
        if prepared.method == "HEAD":
            first.append("--head")
        elif prepared.method != ("POST" if has_body else "GET"):
            first += ["--request", prepared.method]
        lines = [" ".join([*first, shlex.quote(prepared.url)])]
        if prepared.options.follow_redirects:
            lines.append("--location")
        if not prepared.options.verify_tls:
            lines.append("--insecure")
        for name, value in prepared.headers:
            # cURL's notation for a header without a value is "Name;".
            header = f"{name}: {value}" if value else f"{name};"
            lines.append(f"--header {shlex.quote(header)}")
        for part in prepared.parts or []:
            if part.filename:
                field = f"{part.name}=@{part.filename};type={part.content_type}"
                lines.append(f"--form {shlex.quote(field)}")
            else:
                field = f"{part.name}={part.content.decode(errors='replace')}"
                lines.append(f"--form-string {shlex.quote(field)}")
        if prepared.content is not None:
            text = SnippetsService.body_text(prepared)
            lines.append(
                "--data-binary @body.bin"
                if text is None
                else f"--data-raw {shlex.quote(text)}"
            )
        return " \\\n  ".join(lines)

    @staticmethod
    def python(prepared: PreparedRequest) -> str:
        arguments = [repr(prepared.method), repr(prepared.url)]
        if prepared.headers:
            rows = "".join(
                f"        ({name!r}, {value!r}),\n" for name, value in prepared.headers
            )
            arguments.append(f"headers=[\n{rows}    ]")
        if prepared.parts is not None:
            rows = ""
            for part in prepared.parts:
                value = (
                    f"({part.filename!r}, open({part.filename!r}, 'rb'), "
                    f"{part.content_type!r})"
                    if part.filename
                    else f"(None, {part.content.decode(errors='replace')!r})"
                )
                rows += f"        ({part.name!r}, {value}),\n"
            arguments.append(f"files=[\n{rows}    ]")
        elif prepared.content is not None:
            text = SnippetsService.body_text(prepared)
            arguments.append(
                "content=open('body.bin', 'rb').read()"
                if text is None
                else f"content={text!r}.encode()"
            )
        if prepared.options.follow_redirects:
            arguments.append("follow_redirects=True")
        if not prepared.options.verify_tls:
            arguments.append("verify=False")
        joined = "".join(f"    {argument},\n" for argument in arguments)
        return (
            f"import httpx\n\nresponse = httpx.request(\n{joined})\n"
            "print(response.status_code)\nprint(response.text)"
        )

    @staticmethod
    def javascript(prepared: PreparedRequest) -> str:
        lines: list[str] = []
        options = [f"  method: {json.dumps(prepared.method)},"]
        if prepared.headers:
            rows = "".join(
                f"    [{json.dumps(name)}, {json.dumps(value, ensure_ascii=False)}],\n"
                for name, value in prepared.headers
            )
            options.append(f"  headers: [\n{rows}  ],")
        if prepared.parts is not None:
            lines.append("const form = new FormData();")
            for part in prepared.parts:
                value = (
                    f"fileInput.files[0], {json.dumps(part.filename)}"
                    if part.filename
                    else json.dumps(
                        part.content.decode(errors="replace"), ensure_ascii=False
                    )
                )
                lines.append(f"form.append({json.dumps(part.name)}, {value});")
            lines.append("")
            options.append("  body: form,")
        elif prepared.content is not None:
            text = SnippetsService.body_text(prepared)
            options.append(
                "  body: file,"
                if text is None
                else f"  body: {json.dumps(text, ensure_ascii=False)},"
            )
        if not prepared.options.follow_redirects:
            options.append('  redirect: "manual",')
        lines.append(f"const response = await fetch({json.dumps(prepared.url)}, {{")
        lines += options
        lines += [
            "});",
            "console.log(response.status);",
            "console.log(await response.text());",
        ]
        return "\n".join(lines)
