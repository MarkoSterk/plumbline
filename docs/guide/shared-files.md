# Share through a file

A workspace can follow a file. If the file is in a repository or a shared folder, everybody in the team gets the same collections and environments. Plumbline reads the file at every start and brings the workspace up to date.

## Set it up

1. [Export the workspace](import-export.md#export-everything) without the values of secret variables. Put the file where your team can reach it, for example into your repository.
2. Name the file in the [settings](settings.md#change-a-setting). Write the full path, with `/` instead of `\`:

    ```ini
    PATERA_SHARED_WORKSPACES_SERVICE__FILES=["C:/projects/shop/shared.plumbline.json"]
    ```

    For several files, put commas between them: `["C:/a.json", "C:/b.json"]`. Each file holds one workspace.

3. Start Plumbline again.

Everyone in the team does steps 2 and 3 on their own computer.

## Work with it

The [menu of workspaces](workspaces.md) has two more entries now:

- **Save to shared file** writes your saved changes to the file. Nothing is written before you choose this. Then commit the file, or let your shared folder pass it on.
- **Load shared files again** reads the files without a restart, for example after you pulled changes.

## When both sides have changes

If the file has changed, its contents replace those of the workspace. If you have also made changes that are not in the file, Plumbline first copies your version to a new workspace named *… (my changes)*. Nothing is lost, but nothing is merged either: bring your changes over by hand, then save to the shared file.

!!! note

    Values that requests [capture](checks.md#capture-values) count as changes too. Mark those variables as secret to avoid this.

If the file has changed since you loaded it, you cannot save over it. Load the shared files again first.

## What stays on your computer

- **Values of secret variables** are never in the file. Each person enters their own once, and they stay when the file is loaded again.
- **Attached files** are not in the file. Attach them once on each computer.
- **Python tests** that are new or changed are [turned off](tests.md#tests-from-other-people) until you have read them.

!!! warning

    Tokens and passwords typed under *Credentials* do get into the file. Use [secret variables](variables.md#secret-variables) for them, and look at the file before you commit it.

## Good to know

- If a file is missing or not valid, Plumbline says so and keeps what it had.
- If you delete a workspace that follows a file, it comes back at the next start. Remove the file from the settings first.
