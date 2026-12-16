from typing import TYPE_CHECKING

from patera.desktop import Desktop

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkbenchDesktop(Desktop["App"]):
    """The desktop window, with downloads allowed for exports and responses."""

    def show_window(self, url: str, dev_tools: bool = False) -> None:
        # Imported here: only the desktop:run command needs the GUI toolkit.
        import webview

        webview.settings["ALLOW_DOWNLOADS"] = True
        super().show_window(url, dev_tools)
