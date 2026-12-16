"""The start of the packaged program. desktop.spec builds it."""

import ctypes
import os
import sys

from patera.desktop import run_in_window

from app import App
from app.extensions.workbench_desktop import WorkbenchDesktop
from app.services.schema_guard import SchemaGuard

if __name__ == "__main__":
    # The program has no console. pywebview would replace the missing streams with ones
    # in the encoding of Windows, and Patera's text at the start cannot be written there.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    try:
        WorkbenchDesktop.allow_downloads()
        run_in_window(App)
    except Exception as error:
        # Without this, the program would just disappear.
        if sys.platform == "win32":
            text = SchemaGuard.problem or (
                f"Plumbline could not start: {error}\n\n"
                "The folder %APPDATA%\\Plumbline\\logs has more details."
            )
            ctypes.windll.user32.MessageBoxW(None, text, "Plumbline", 0x10)  # An error icon
        raise SystemExit(1) from error
