# Tests

```sh
uv run patera test
```

Arguments go to pytest, for example `uv run patera test -k open_api`. The example API has tests of its own:

```sh
cd example_app
uv run patera test
```

## How the tests work

The tests call the HTTP API of Plumbline with `PateraTestClient`. Each one gets a fresh application with its own database in a temporary folder, so your data is never touched. Where a request needs a server to answer it, `tests/target_server.py` starts a small one on your computer.

| File | What it tests |
| --- | --- |
| `test_exchanges.py` | Sending, variables, credentials, bodies, checks and captures |
| `test_scripts.py` | Python tests |
| `test_open_api.py` | The import of OpenAPI documents |
| `test_transfer.py` | Import and export in the Postman format, and cURL |
| `test_workspace.py`, `test_workspaces.py` | Collections and environments, and several workspaces |
| `test_schema_guard.py` | Updates of the packaged program, and older versions with newer data |
| `test_shared_workspaces.py` | Workspaces that follow a file |

There are no automated tests for the interface. Try your changes there by hand, with the [example API](index.md#try-it-with-the-example-api).
