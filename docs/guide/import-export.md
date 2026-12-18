# Import and export

## Import

Choose **Import** at the top of the sidebar, then paste the content, or choose or drop a file. Plumbline recognizes what it is:

| Content | What you get |
| --- | --- |
| The URL of an OpenAPI document, or its JSON or YAML | [Collections with all requests of the API](openapi.md) |
| A collection from Postman (version 2.0 or 2.1) | A new collection |
| An environment from Postman | A new environment |
| A workspace file from Plumbline | One or more new workspaces |
| A cURL command | A new tab with the request |

An import never replaces anything you already have.

If something could not be taken over, a list tells you what. Most often these are files that you need to attach again, because exports only contain their names.

## Move from Postman

1. In Postman, export your collections (as version 2.1) and environments.
2. Import each file into Plumbline.

Folders, requests, variables and the credentials *Bearer*, *Basic* and *API key* come along. Other kinds of sign-in are left out, and so are scripts. In their place, use [checks and captures](checks.md) or [tests](tests.md).

## Export one collection or environment

Choose **Export** in its menu (**⋯**). The file has the Postman format (version 2.1), so Postman and many other programs can read it.

Checks, captures and tests are in the file too, but only Plumbline reads them.

## Export everything

Choose **Export** at the top of the sidebar. It saves the whole workspace in one file, or all workspaces if you have several. This is also a good way to make a backup, or to move to another computer.

![The dialog for exporting a whole workspace](../assets/images/export.png)

Importing the file creates new workspaces. The file has Plumbline's own format, so use the single exports for Postman.

## What is in an export

| | In the file |
| --- | --- |
| Collections, folders, requests, environments and globals | Yes |
| Tokens and passwords typed under *Credentials* | **Yes, always** |
| Values of [secret variables](variables.md#secret-variables) | Only if you tick it in the dialog for everything |
| Attached files | Only their names |
| History and cookies | No |

!!! warning

    Check who gets the file. To keep tokens out of it, store them in secret variables.
