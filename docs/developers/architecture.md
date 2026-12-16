# Architecture

Plumbline is a local web application. A Patera server holds the data and sends the requests, and a page in the browser or in a desktop window is the interface.

## Why the server sends the requests

The page never calls the tested API itself. It gives the request as a *draft* to the server, which fills in variables and sends it. This avoids the limits that browsers put on pages, such as CORS and forbidden headers, and makes the exact time of each phase available.

## Folders

| Folder in `app/` | What is in it |
| --- | --- |
| `controllers/` | The HTTP API under `/api`, and the page |
| `services/` | The logic. Controllers only call services. |
| `repositories/`, `models/` | Access to the database, and its tables |
| `schemas/` | The Pydantic models of the HTTP API |
| `domain/` | Data that moves between services, such as a prepared request or the tree of a collection |
| `utils/` | Classes with static methods: the readers and writers for OpenAPI, Postman and cURL, JSON paths, checks |
| `harness/` | Runs Python tests, in a process of its own |
| `middleware/` | Refuses calls from other hosts and origins |
| `migrations/` | The SQL files of the database |
| `cli/`, `extensions/` | The installer command, and the desktop window |
| `templates/`, `static/` | The page with its scripts and styles |

Each class has its own file. `CLAUDE.md` in the project folder lists the conventions.

## What happens on a send

1. The page posts the draft to `/api/exchanges`.
2. `VariablesService` collects the variables. The environment wins over the collection, which wins over the globals.
3. `RequestComposer` fills them in, finds the inherited credentials, and builds the body.
4. `HttpSender` sends the request with httpx and measures the phases.
5. `ExchangeService` runs Python tests and checks, then stores captured values.
6. `HistoryService` records the exchange without the credentials that were filled in.
7. The page runs JavaScript tests in a sandboxed frame and adds their results to the history.

An exchange that fails, for example because the server is down, is a normal answer with an `error` in it.

## The HTTP API

While Plumbline runs from source, its own API is described at <http://localhost:4780/openapi/docs>. It exists for the page and may change with any version.

`LocalOnlyMiddleware` answers only under the names in `ALLOWED_HOSTS` and only to pages from the same origin. The API has no sign-in and holds credentials, so keep it that way.

## The database

The database is one SQLite file. Migrations are numbered SQL files in `app/migrations`. Never change one that was released; add a new file with the next number, then run:

```sh
uv run patera cli migrate:migrate
```

`SchemaGuard` compares the database with the migrations at every start. From source, it stops with a message when they differ. The packaged program applies new migrations by itself, and first copies the database to `plumbline-before-update-<schema version>.db`. A program that is older than the database refuses to start and says how to continue.

## Files

Single collections and environments are exported in the Postman format 2.1. What that format has no place for is under the key `x-plumbline` of each request, so an import into Plumbline loses nothing.

A workspace file puts those same parts together:

```json
{
  "plumbline_workspaces": 1,
  "workspaces": [
    { "name": "Shop", "collections": [], "environments": [], "globals": [] }
  ]
}
```

The number is the version of the format. Plumbline refuses files with another one.

## Tests in Python and JavaScript

Python tests run in a separate process with a time limit, so that an endless loop cannot block the application. That process is not a sandbox. For this reason, `TransferService` and `LocalDetails` turn off Python tests that come from a file.

JavaScript tests run in a worker inside a frame without an origin, and a content security policy blocks the network.
