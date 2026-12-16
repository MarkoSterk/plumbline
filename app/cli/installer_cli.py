from typing import TYPE_CHECKING

from patera.cli import CLIController, cli_controller, command
from patera.injectable import Inject

from app.services.installer_builder import InstallerBuilder

if TYPE_CHECKING:
    from app import App  # noqa: F401


@cli_controller(name="installer")
class InstallerCLI(CLIController["App"]):
    """Commands for the Windows installer."""

    builder: Inject[InstallerBuilder]

    @command("build", help="Package the program and build its Windows installer")
    async def build(self) -> None:
        print(f"Built {self.builder.build()}")
