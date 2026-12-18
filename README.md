# Plumbline

A local workbench for testing HTTP APIs, built with [Patera](https://patera.markosterk.com) and SQLite. Everything you save stays on this computer.

**Documentation:** https://plumbline.markosterk.com/ (written in [docs](docs/index.md))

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

### As a program

```sh
scripts/build.sh          # macOS and Linux (or Git Bash on Windows)
scripts\build.ps1         # Windows (or PowerShell 7 on macOS and Linux)
```

Both run the tests and build Plumbline for the system they run on, in `dist/installer/`:

| System | Result |
| --- | --- |
| Windows | `PlumblineSetup-X.Y.Z.exe`, an installer. Needs [Inno Setup](https://jrsoftware.org/isdl.php). |
| macOS | `Plumbline-X.Y.Z-macos-<processor>.dmg`, with `Plumbline.app` |
| Linux | `Plumbline-X.Y.Z-linux-<processor>.tar.gz`, with the folder `Plumbline` |

PyInstaller only builds for the system it runs on. For a release, GitHub builds all of them: pushing a tag such as `v0.3.0` (`scripts/release.sh` or `scripts/release.ps1`) starts [the workflow Release](.github/workflows/release.yml), which builds on Windows, macOS and Linux and publishes the release. The program keeps its data, logs and an optional `settings.env` in `%APPDATA%\Plumbline`, `~/Library/Application Support/Plumbline` or `~/.local/share/Plumbline`, and applies new migrations at the start. Settings for the program are in `desktop.env`, not `.env`. Python code in the Tests tab does not run in the packaged program. See [Build the program](docs/developers/packaging.md).

## What it does

- **Requests**: any method, query parameters, headers, and JSON, text, form, file, URL-encoded and GraphQL bodies. Paste a cURL command into the URL field to fill in a request.
- **Credentials**: bearer token, basic and API key, per request or inherited from a folder or collection.
- **Workspaces**: each has its own collections, environments, globals, history and open tabs. Switch, add, rename and delete them with the button under the app's name, and move collections and environments between them from their menus.
- **Collections**: nested folders, drag and drop, and a runner with rounds, pauses and stop at the first failure.
- **Variables**: `{{name}}` from the environment, the collection or the globals, plus generated values such as `{{$uuid}}`.
- **Checks and captures**: compare the status, time, headers, body or a JSON value, and store values from a response as variables, for example a login token.
- **Tests**: Python or JavaScript code that looks at the response after every send and in collection runs. JavaScript runs in a sandbox without network access. Python runs as a program on this computer with your rights, so imported Python tests stay off until you turn them on.
- **Responses**: tree (for JSON and XML), formatted, raw and preview views, search, headers, what was really sent, redirects, and the time each phase took.
- **History, cookies, and code** for cURL, Python and JavaScript.
- **APIs with an OpenAPI document**: import its URL, or the file, and get all requests at once, see below.
- **Import and export** of single collections and environments in the Postman v2.1 format.
- **Export everything**: the Export button saves a whole workspace, or all of them, in one file. Importing it adds new workspaces and replaces nothing. This file is Plumbline's own format, so use the single exports for Postman.

Not included: Postman's pre-request and test scripts (an import lists the ones it leaves out), OAuth 2 sign-in flows, WebSocket and gRPC, mock servers, OpenAPI documents of version 2, and syncing or sharing.

## Import an API from its OpenAPI document

Choose **Import** and paste the URL of the document, for example `http://localhost:4790/openapi/specs.json`. For a Patera application the address alone, `http://localhost:4790`, is enough. The file itself works too, in JSON or YAML.

- Every group of the OpenAPI interface becomes a collection. Requests without a group go into a collection with the name of the API.
- Each request gets its method, URL, query, headers and body (JSON, form, URL-encoded, text or file). Values come from the examples and defaults in the document, or else fit the type. Optional query parameters and headers are there but turned off. The types of the body fields are listed in the notes on the Options tab.
- The address of the API is the variable `base_url` of each collection, and parts of the path, such as `{{product_id}}`, are variables too. An environment with `base_url` overrules all the collections at once.
- If the API asks for credentials, the requests use variables such as `{{token}}`, which you add to an environment or collection.
- Importing again adds new collections and changes none of the old ones.

[example_app](example_app/README.md) is a small API to try this with.

## Share a workspace through a file

A workspace can follow a file, for example one that is committed to a repository. The file is read at every start, and the workspace is brought up to date with it.

1. Export the workspace with the Export button, without secret values, and put the file where you want it.
2. Name it in `.env`. Paths are relative to the folder the app is started in, and each file holds one workspace:

   ```sh
   PATERA_SHARED_WORKSPACES_SERVICE__FILES=["shared.plumbline.json"]
   ```

3. Restart. The menu of workspaces now has **Save to shared file** and **Load shared files again**.

- A changed file replaces the collections, requests and environments of its workspace. An unchanged file leaves the workspace alone.
- Your changes are not written to the file until you choose **Save to shared file**. If the file changes first, your version is kept in a new workspace named "… (my changes)", and nothing is merged. Values that requests capture count as changes too, unless the variable is marked as secret.
- Values of secret variables never get into the file. Enter them once; they stay on your computer when the file is loaded again. Tokens and passwords typed under Credentials do get into the file, so use secret variables for those.
- Attached files are not in the file either. Files you attached stay attached while the request keeps the same file name.
- New or changed Python tests from the file are off until you turn them on.
- If a file is missing or invalid, the app says so and keeps what it had.
- A deleted workspace comes back at the next start while its file is still in the setting.

## Data and safety

- Data is in `plumbline.db` in the project folder. Settings are in `.env`.
- Tokens, passwords and secret variables are stored there unencrypted. The history hides credential headers, and exports leave out the values of secret variables unless you ask for them. Tokens and passwords typed under Credentials are always in an export.
- The app listens on this computer only and refuses calls from other websites. It has no sign-in, so do not expose its port.
- Cookies set by APIs are shared by all workspaces and forgotten when the app stops.

## Tests

```sh
uv run patera test
```

## License

[MIT](LICENSE)
