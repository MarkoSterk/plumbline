from typing import TYPE_CHECKING

from patera.desktop import Desktop

if TYPE_CHECKING:
    from app import App  # noqa: F401


class WorkbenchDesktop(Desktop["App"]):
    """The desktop window. Its settings are WORKBENCH_DESKTOP in the configuration."""
