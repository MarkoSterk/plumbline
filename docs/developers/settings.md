# Settings

Plumbline reads its settings as Patera does: the value of `PATERA_HTTP_SENDER__USER_AGENT` becomes `USER_AGENT` in the settings of `HttpSender`.

| File | Used by |
| --- | --- |
| `.env` | Plumbline from source |
| `.env.test` | The tests |
| `desktop.env` | The packaged program. The file is built into it, and anyone can read it there, so never put secrets in it. |
| `settings.env` in the data folder | One installation of the packaged program, see [the user guide](../guide/settings.md) |

Environment variables win over all files, and `settings.env` wins over `desktop.env`.

When you change a setting that should also apply to the program, change both `.env` and `desktop.env`.

## All settings

The [limits for users](../guide/settings.md#the-settings) are in the user guide. The other ones are:

| Name | Meaning |
| --- | --- |
| `PATERA_PORT` | The port from source, 4780. The packaged program picks a free one. |
| `PATERA_LOCAL_ONLY_MIDDLEWARE__ALLOWED_HOSTS` | Host names under which Plumbline answers |
| `PATERA_CORS_ENABLED` | Stays `false`, because other pages must not reach the API |
| `PATERA_WORKBENCH_DB__DATABASE_URI` | Where the database is, relative to the folder the command runs in |
| `PATERA_PYTHON_TESTS_SERVICE__TIMEOUT_SECONDS` | How long Python tests may run |
| `PATERA_WORKBENCH_DESKTOP__…` | Title, icon, size and background of the window |
| `PATERA_DEFAULT_LOGGER__LEVEL`, `PATERA_LOG_FILES__LEVEL` | How much is logged on the screen and in files |

From source, paths in `PATERA_SHARED_WORKSPACES_SERVICE__FILES` are relative to the folder that Plumbline is started in, so a shared file in the same repository can be named `["shared.plumbline.json"]`.

## Add a setting

Declare the field, with its type only, in the configuration class of the service, for example `HttpSenderConfig`. Put the value into `.env`, `.env.test` and `desktop.env`. A configuration class for a new service also needs a field in `app/config.py`.
