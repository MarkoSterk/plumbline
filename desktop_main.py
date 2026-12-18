"""The start of the packaged program. desktop.spec builds it."""

import ctypes
import multiprocessing
import os
import subprocess
import sys


def main() -> None:
    # Imported here, so that a helper process (see below) does not load the application.
    from patera.desktop import run_in_window

    from app import App
    from app.services.schema_guard import SchemaGuard

    if sys.platform.startswith("linux"):
        # The Linux program comes with Qt only. Without this, pywebview tries GTK first.
        os.environ.setdefault("PYWEBVIEW_GUI", "qt")
    try:
        run_in_window(App)
    except Exception as error:
        # The program has no console, so without this it would just disappear.
        if sys.platform == "win32":
            text = SchemaGuard.problem or (
                f"Plumbline could not start: {error}\n\n"
                "The folder %APPDATA%\\Plumbline\\logs has more details."
            )
            ctypes.windll.user32.MessageBoxW(None, text, "Plumbline", 0x10)  # An error icon
        elif sys.platform == "darwin":
            text = SchemaGuard.problem or (
                f"Plumbline could not start: {error}\n\n"
                "The folder ~/Library/Application Support/Plumbline/logs has more details."
            )
            script = "on run argv\ndisplay alert \"Plumbline\" message (item 1 of argv) as critical\nend run"
            subprocess.run(["osascript", "-e", script, text], check=False)
        raise SystemExit(1) from error


if __name__ == "__main__":
    # multiprocessing starts helper processes, such as its resource tracker on
    # macOS and Linux, with sys.executable: in the packaged program, that is
    # the program itself. This runs the helper and stops, instead of starting
    # another copy of Plumbline, which would start a helper of its own, and so on.
    multiprocessing.freeze_support()
    main()
