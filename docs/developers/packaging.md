# Build the Windows program

## The program

```sh
uv run patera cli desktop:package
```

This makes the folder `dist/desktop/Plumbline` with `Plumbline.exe` and the folder `_internal`. The program needs both, so always move or copy the whole folder.

The build uses PyInstaller with `desktop.spec`, and the settings in `desktop.env`. The program starts with `desktop_main.py`, which shows a message when Plumbline cannot start. PyInstaller cannot see modules that are imported by name, such as database drivers; add them to `HIDDEN_IMPORTS` in `desktop.spec`.

The program differs from running the source in a few ways:

- Its data, logs and `settings.env` are in `%APPDATA%\Plumbline`.
- It applies new migrations at the start.
- It cannot run Python tests, because it has no Python interpreter to start.

!!! tip "Test a build without touching your data"

    Start the program from a terminal in which `APPDATA` points to an empty folder. If it does not start, read the files in `Plumbline\logs` there.

    ```powershell
    $env:APPDATA = "C:\temp\plumbline-test"
    dist\desktop\Plumbline\Plumbline.exe
    ```

## The installer

Install [Inno Setup](https://jrsoftware.org/isdl.php) first, then run:

```sh
uv run patera cli installer:build
```

This builds the program and then `dist/installer/PlumblineSetup-X.Y.Z.exe`, with the version in its name, as described in `installer.iss`.

- The version comes from `pyproject.toml`.
- A newer installer replaces the program in place. Windows recognizes it by the `AppId` in `installer.iss`, so never change that.
- An older installer asks before it replaces a newer version.
- Uninstalling leaves the data of the user alone.

## Release a version

Describe every change that users notice in `docs/release-notes.md`, in the same commit as the change. Collect them at the top of the list, below a heading that you add after each release:

```markdown
## Unreleased

### Fixed

- What was wrong, and that it works now.
```

Use the headings **New**, **Changed** and **Fixed**, and write for people who use the program.

The PowerShell scripts in `scripts/` do the steps of a release. Run them from the project folder:

```powershell
scripts\bump-version.ps1 minor
scripts\release.ps1 -DryRun
scripts\release.ps1
```

| Script | What it does |
| --- | --- |
| `bump-version.ps1` | Raises the `major`, `minor` or `patch` number (`patch` if you name none), or sets `-Version 1.0.0`. It changes `pyproject.toml`, `uv.lock` and `USER_AGENT` in `.env` and `desktop.env`, gives the heading **Unreleased** in the release notes the new version and the date, and commits these files. It stops when there are no notes. |
| `build.ps1` | [Runs the tests](testing.md) and builds the installer. `-SkipTests` leaves out the tests. |
| `release.ps1` | Checks that everything is committed on `main` and that the version is new, runs `build.ps1`, and asks before it pushes `main` and creates the release `vX.Y.Z` with the installer and the notes of this version. |

`-DryRun` makes the checks and shows the commands, but builds, pushes and publishes nothing. To try the installer as an update over the version before, run `build.ps1` first and then `release.ps1 -SkipBuild`, which publishes the installer you tried.

`release.ps1` creates the release with the [GitHub CLI](https://cli.github.com). Install it once, and sign in:

```powershell
winget install GitHub.cli
gh auth login
```

Without it, the script opens the filled-in release page and the folder of the installer. Add the installer there and choose **Publish release**. With it, `-Draft` creates a draft to look at first.

Every version keeps its tag, release and installer, so users can [install an older one](../guide/install.md#use-an-older-version). Never delete or replace a release: raise the version instead. The release also publishes the [documentation of its version](documentation.md#versions), with a button that downloads `PlumblineSetup-X.Y.Z.exe` from the release. So the installer must be in the release, under exactly this name, when you publish it.

!!! tip "If PowerShell refuses to run the scripts"

    Allow local scripts for your user once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
