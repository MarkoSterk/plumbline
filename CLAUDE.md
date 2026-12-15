<!-- patera:agents:start -->
## Patera framework

For Patera work, read [.claude/skills/patera/SKILL.md](.claude/skills/patera/SKILL.md) and the topic references relevant to the change.
Follow this project's existing structure and dependency versions. Use the installed framework source to resolve API differences.
- Type backend controllers, services and application-specific extensions with the concrete application class: `Controller["App"]`, `Service["App"]` and `BaseExtension["App", ExtensionConfig]`. Use `Service` for application logic and `BaseExtension` only for classes that register controllers, routes or middleware. Import the application class under `if TYPE_CHECKING:` to avoid circular imports. Keep configuration models and injected dependencies importable at runtime.
- Always use named members of `HttpStatus` from `patera` for HTTP statuses in responses, decorators, exceptions, and test assertions. Never write a bare integer status code.
- Explicitly decorate every HTTP controller endpoint with `@produces` for its response media type and success status. Add `@consumes` and a `RequestBody[Model]` parameter to endpoints accepting request bodies (JSON bodies may also use types such as `RequestBody[list[Model]]`), `QueryParams[Model]` for query-string models, `Files[...]` parameters for multipart files kept apart from the form fields, `Headers[Model]`/`Cookies[Model]` for headers and cookies, and `@open_api_docs(Descriptor(...))` for expected error responses. Import these from `patera.controller` and keep their metadata consistent with the endpoint's actual behavior.
- Put every application setting that can reasonably be expressed as data in the project's `.env` file. Declare custom fields on `Config` with type annotations only. Assign values there only when they require Python, such as `REQUEST_CLASS` and `RESPONSE_CLASS`, or when computing them is more practical, such as deriving `BASE_PATH` from `__file__`.

Place each application class in its own file, including controllers, middleware, extensions, services, models, and schemas. Keep persistence models in models/ and Pydantic schemas in schemas/, with a separate subpackage for each model or schema unless they are directly connected. Connected classes may share a subpackage, but still use one file per class. See the skill's application reference for the directory layout.
Group related utility functions in a utility class and define each with `@staticmethod`. Avoid standalone utility functions.
Controllers and injected services are shared: keep request state in local variables or request context. Register infrastructure during construction and manage resources through startup/shutdown hooks.
Run the relevant project tests; use PateraTestClient as an async context manager for HTTP tests so lifespan hooks run.
<!-- patera:agents:end -->
