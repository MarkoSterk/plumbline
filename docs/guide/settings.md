# Settings

Plumbline works without any settings. A few limits can be changed in a text file.

## Change a setting

1. Close Plumbline.
2. Press ++win+r++, enter `%APPDATA%\Plumbline` and press ++enter++. This folder has your data.
3. Open the file `settings.env` with a text editor, or create it. Leave the lines that are already there.
4. Add one line for each setting, then save the file and start Plumbline.

For example, this keeps 2000 requests in the history and sends requests through the proxy of your system:

```ini
PATERA_HISTORY_SERVICE__MAX_ENTRIES=2000
PATERA_HTTP_SENDER__USE_SYSTEM_PROXY=true
```

If you run Plumbline from source, the settings are in the file `.env` of the project, see [Settings for developers](../developers/settings.md).

## The settings

| Name | Usual value | Meaning |
| --- | --- | --- |
| `PATERA_HISTORY_SERVICE__MAX_ENTRIES` | `500` | How many requests the [history](history.md) keeps in each workspace |
| `PATERA_HISTORY_SERVICE__MAX_BODY_CHARS` | `500000` | How much of each response the history keeps, in characters |
| `PATERA_HTTP_SENDER__MAX_RESPONSE_BYTES` | `20971520` | How much of a response is read, in bytes (20 MB) |
| `PATERA_HTTP_SENDER__USE_SYSTEM_PROXY` | `false` | Whether requests go through the proxy of the system |
| `PATERA_HTTP_SENDER__USER_AGENT` | `Plumbline/` and the version | The `User-Agent` header, unless a request has its own |
| `PATERA_MAX_CONTENT_LENGTH` | `52428800` | The largest request body and import, in bytes (50 MB) |
| `PATERA_SHARED_WORKSPACES_SERVICE__FILES` | `[]` | Files that workspaces follow, see [Share through a file](shared-files.md) |
