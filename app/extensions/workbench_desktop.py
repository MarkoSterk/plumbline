from typing import TYPE_CHECKING

from patera.desktop import Desktop

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkbenchDesktop(Desktop["App"]):
    """The desktop window, with downloads allowed for exports and responses."""

    def show_window(self, url: str, dev_tools: bool = False) -> None:
        self.allow_downloads()
        super().show_window(url, dev_tools)

    @staticmethod
    def allow_downloads() -> None:
        """
        Without this, pywebview cancels every download. The packaged program does
        not call show_window, so desktop_main.py calls this itself.
        """
        # Imported here: only a desktop window needs the GUI toolkit.
        import webview

        webview.settings["ALLOW_DOWNLOADS"] = True
