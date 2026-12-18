# Build the program

Plumbline is packaged with PyInstaller, which only builds for the system it runs on. Build on each system yourself, or let [GitHub build all of them](#release-a-version) for a release.

## Build on this computer

Run the build script of your shell from the project folder:

```sh
scripts/build.sh
```

```powershell
scripts\build.ps1
```

`build.sh` runs on macOS and Linux, and in Git Bash on Windows. `build.ps1` runs in PowerShell on Windows, and in [PowerShell 7](https://learn.microsoft.com/powershell/scripting/install/installing-powershell) on macOS and Linux. Both [run the tests](testing.md) and then build, in `dist/installer`:

| System | Result | Needs |
| --- | --- | --- |
| Windows | `PlumblineSetup-X.Y.Z.exe`, the installer | [Inno Setup](https://jrsoftware.org/isdl.php) |
| macOS | `Plumbline-X.Y.Z-macos-arm64.dmg` (or `x86_64` on an Intel Mac), a disk image with `Plumbline.app` | |
| Linux | `Plumbline-X.Y.Z-linux-x86_64.tar.gz`, the folder `Plumbline` | The libraries of Qt, see below |

The version comes from `pyproject.toml`. `--skip-tests` (`-SkipTests` in PowerShell) leaves out the tests.

!!! note "Linux"

    The Linux program shows its window with Qt, which `uv sync` installs on Linux only. PyInstaller loads Qt while it builds, so Qt's system libraries must be there. On Ubuntu:

    ```sh
    sudo apt install libglib2.0-0 libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libfontconfig1 \
      libdbus-1-3 libnss3 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libxtst6 libxkbfile1 \
      libminizip1 libopus0 libsnappy1v5 libwebp7 libwebpdemux2 libwebpmux3 liblcms2-2
    ```

    The program runs on Linux systems at least as new as the one it was built on. Releases are built on Ubuntu 22.04.

## The program

The build scripts first package the program, which you can also do alone:

```sh
uv run patera cli desktop:package
```

This makes `dist/desktop/Plumbline`: the program and the folder `_internal`, which it needs, so always move or copy the whole folder. On macOS it also makes `dist/desktop/Plumbline.app`.

The build uses PyInstaller with `desktop.spec`, and the settings in `desktop.env`. The program starts with `desktop_main.py`, which shows a message on Windows when Plumbline cannot start. PyInstaller cannot see modules that are imported by name, such as database drivers; add them to `HIDDEN_IMPORTS` in `desktop.spec`. The macOS app takes its icon from `app/static/plumbline.icns`, and Windows from `plumbline.ico`.

The program differs from running the source in a few ways:

- Its data, logs and `settings.env` are in its data folder: `%APPDATA%\Plumbline` on Windows, `~/Library/Application Support/Plumbline` on macOS and `~/.local/share/Plumbline` on Linux.
- It applies new migrations at the start.
- It cannot run Python tests, because it has no Python interpreter to start.

!!! tip "Test a build without touching your data"

    Start the program from a terminal in which the data folder is somewhere else. If it does not start, read the files in `Plumbline/logs` there.

    ```powershell
    $env:APPDATA = "C:\temp\plumbline-test"
    dist\desktop\Plumbline\Plumbline.exe
    ```

    ```sh
    HOME=/tmp/plumbline-test dist/desktop/Plumbline.app/Contents/MacOS/Plumbline   # macOS
    XDG_DATA_HOME=/tmp/plumbline-test dist/desktop/Plumbline/Plumbline             # Linux
    ```

## The Windows installer

```sh
uv run patera cli installer:build
```

This is what the build scripts run on Windows. It packages the program and then builds `dist/installer/PlumblineSetup-X.Y.Z.exe`, as described in `installer.iss`.

- A newer installer replaces the program in place. Windows recognizes it by the `AppId` in `installer.iss`, so never change that.
- An older installer asks before it replaces a newer version.
- Uninstalling leaves the data of the user alone.

The macOS app has its own identifier, `BUNDLE_ID` in `desktop.spec`. Never change that either.

## Release a version

Describe every change that users notice in `docs/release-notes.md`, in the same commit as the change. Collect them at the top of the list, below a heading that you add after each release:

```markdown
## Unreleased

### Fixed

- What was wrong, and that it works now.
```

Use the headings **New**, **Changed** and **Fixed**, and write for people who use the program.

The scripts in `scripts/` do the steps of a release. Run them from the project folder, the `.sh` scripts on macOS and Linux:

```sh
scripts/bump-version.sh minor
scripts/release.sh --dry-run
scripts/release.sh
```

or the `.ps1` scripts in PowerShell:

```powershell
scripts\bump-version.ps1 minor
scripts\release.ps1 -DryRun
scripts\release.ps1
```

| Script | What it does |
| --- | --- |
| `bump-version` | Raises the `major`, `minor` or `patch` number (`patch` if you name none), or sets an exact version (`--version 1.0.0`, `-Version 1.0.0`). It changes `pyproject.toml`, `uv.lock` and `USER_AGENT` in `.env` and `desktop.env`, gives the heading **Unreleased** in the release notes the new version and the date, and commits these files. It stops when there are no notes. |
| `build` | Runs the tests and builds for this computer, [see above](#build-on-this-computer). A release does not need it. |
| `release` | Checks that everything is committed on `main`, that the version is new and has release notes, and runs the tests. Then it asks before it pushes `main` and the tag `vX.Y.Z`. |

The dry run makes the checks and shows the commands, but pushes nothing.

The tag starts the workflow **Release** on GitHub (`.github/workflows/release.yml`). It runs the tests, builds the Windows installer, the macOS app for Apple and Intel processors and the Linux program, each on its own machine, and creates the release `vX.Y.Z` with them, a file of their SHA-256 checksums, and the version's part of the release notes. Then it publishes the [documentation of the version](documentation.md#versions). Follow it on the **Actions** tab of the repository. If it fails, the tag stays: fix the cause, raise the version and release again.

!!! note "If the build for Apple-chip Macs is missing"

    GitHub often has too few Apple-chip Macs, and then that build waits long or fails. The release is made without it, and the run shows a warning. Build the disk image on a Mac with Apple chip and add it to the release with the [GitHub CLI](https://cli.github.com):

    ```sh
    git checkout vX.Y.Z
    scripts/build.sh
    gh release upload vX.Y.Z dist/installer/Plumbline-X.Y.Z-macos-arm64.dmg
    git checkout main
    ```

    `SHA256SUMS.txt` in the release then has no checksum for it. The other builds must succeed, or there is no release.

To try the builds of all systems before a release, open the workflow **Release** on the **Actions** tab and choose **Run workflow**. It only builds, and the builds are under **Artifacts** on the page of the run.

Every version keeps its tag, release and builds, so users can [install an older one](../guide/install.md#use-an-older-version). Never delete or replace a release: raise the version instead. The download buttons of the [installation page](../guide/install.md) lead to the files of the release, so their names must not change.

!!! tip "If PowerShell refuses to run the scripts"

    Allow local scripts for your user once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
