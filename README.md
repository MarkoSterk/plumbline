# Plumbline

A local workbench for testing HTTP APIs, built with [Patera](https://patera.markosterk.com) and SQLite. Everything you save stays on this computer.

## Start

```sh
uv sync
uv run patera cli migrate:migrate
```

In the browser, at http://localhost:4780:

```sh
uv run patera dev
```

Or in its own window:

```sh
uv run patera cli desktop:run
```

Run `migrate:migrate` again after pulling new migrations. The app refuses to start, and says so, when the database is behind.

## What it does

- **Requests**: any method, query parameters, headers, and JSON, text, form, file, URL-encoded and GraphQL bodies. Paste a cURL command into the URL field to fill in a request.
- **Credentials**: bearer token, basic and API key, per request or inherited from a folder or collection.
- **Workspaces**: each has its own collections, environments, globals, history and open tabs. Switch, add, rename and delete them with the button under the app's name, and move collections and environments between them from their menus.
- **Collections**: nested folders, drag and drop, and a runner with rounds, pauses and stop at the first failure.
- **Variables**: `{{name}}` from the environment, the collection or the globals, plus generated values such as `{{$uuid}}`.
- **Checks and captures**: compare the status, time, headers, body or a JSON value, and store values from a response as variables, for example a login token.
- **Tests**: Python or JavaScript code that looks at the response after every send and in collection runs. JavaScript runs in a sandbox without network access. Python runs as a program on this computer with your rights, so imported Python tests stay off until you turn them on.
- **Responses**: formatted, raw and preview views, search, headers, what was really sent, redirects, and the time each phase took.
- **History, cookies, and code** for cURL, Python and JavaScript.
- **Import and export** of single collections and environments in the Postman v2.1 format.
- **Export everything**: the Export button saves a whole workspace, or all of them, in one file. Importing it adds new workspaces and replaces nothing. This file is Plumbline's own format, so use the single exports for Postman.

Not included: Postman's pre-request and test scripts (an import lists the ones it leaves out), OAuth 2 sign-in flows, WebSocket and gRPC, mock servers, OpenAPI import, and syncing or sharing.

## Data and safety

- Data is in `plumbline.db` in the project folder. Settings are in `.env`.
- Tokens, passwords and secret variables are stored there unencrypted. The history hides credential headers, and exports leave out the values of secret variables unless you ask for them. Tokens and passwords typed under Credentials are always in an export.
- The app listens on this computer only and refuses calls from other websites. It has no sign-in, so do not expose its port.
- Cookies set by APIs are shared by all workspaces and forgotten when the app stops.

## Tests

```sh
uv run patera test
```
