# Data and safety

## Where your data is

Everything is on your computer, in the folder `%APPDATA%\Plumbline`:

| File | What is in it |
| --- | --- |
| `plumbline.db` | Workspaces, requests, environments, attached files and the history |
| `plumbline-before-update-….db` | A copy from before an update that changed how data is stored, for [going back to an older version](install.md#use-an-older-version). You can delete it when you don't need that. |
| `settings.env` | Your [settings](settings.md) |
| `logs` | Messages that help to find the cause of a problem |

If you run Plumbline from source, `plumbline.db` is in the project folder.

Plumbline sends nothing to its maker or anybody else. It only connects to the addresses you enter.

## Make a backup

Close Plumbline and copy `plumbline.db`. To restore it, close Plumbline and put the file back.

An [export of everything](import-export.md#export-everything) works as well, also between computers. It leaves out the history and attached files.

## Passwords and tokens

!!! warning

    Everything in `plumbline.db` is stored unencrypted, also secret variables. Anyone who can read your files can read them. The copies from before an update are not encrypted either.

*Secret* means that a value is hidden on the screen and left out of exports and shared files. See [Keep tokens out of your files](credentials.md#keep-tokens-out-of-your-files) and [Credentials in the history](history.md#credentials-in-the-history).

## Who can reach Plumbline

Plumbline answers only on your own computer, and it refuses calls from websites you visit. It has no sign-in, so don't make its port reachable for others.

## Code from others

JavaScript tests run in a sandbox. Python tests run with your rights, so Plumbline turns off the ones you import until you [allow them](tests.md#tests-from-other-people).
