"""The start of the packaged program. desktop.spec builds it."""

import ctypes
import sys

from patera.desktop import run_in_window

from app import App
from app.extensions.workbench_desktop import WorkbenchDesktop
from app.services.schema_guard import SchemaGuard

if __name__ == "__main__":
    try:
        WorkbenchDesktop.allow_downloads()
        run_in_window(App)
    except Exception as error:
        # The program has no console, so without this it would just disappear.
        if sys.platform == "win32":
            text = SchemaGuard.problem or (
                f"Plumbline could not start: {error}\n\n"
                "The folder %APPDATA%\\Plumbline\\logs has more details."
            )
            ctypes.windll.user32.MessageBoxW(None, text, "Plumbline", 0x10)  # An error icon
        raise SystemExit(1) from error
