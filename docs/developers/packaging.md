# Build the Windows program

## The program

```sh
uv run patera cli desktop:package
```

This makes the folder `dist/desktop/Plumbline` with `Plumbline.exe` and the folder `_internal`. The program needs both, so always move or copy the whole folder.

The build uses PyInstaller with `desktop.spec`, and the settings in `desktop.env`. PyInstaller cannot see modules that are imported by name, such as database drivers; add them to `HIDDEN_IMPORTS` in `desktop.spec`.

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

This builds the program and then `dist/installer/PlumblineSetup.exe`, as described in `installer.iss`.

- The version comes from `pyproject.toml`.
- A newer installer replaces the program in place. Windows recognizes it by the `AppId` in `installer.iss`, so never change that.
- Uninstalling leaves the data of the user alone.

## Release a version

1. Raise `version` in `pyproject.toml`, and the version in `USER_AGENT` in `.env` and `desktop.env`.
2. [Run the tests](testing.md).
3. Build the installer, and try it as an update over the version before.
4. Create a [release on GitHub](https://github.com/MarkoSterk/plumbline/releases/new) and attach `PlumblineSetup.exe`. The [installation page](../guide/install.md) links to the latest release.
