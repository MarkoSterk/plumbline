import os
import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.extensions.workbench_desktop import WorkbenchDesktop

if TYPE_CHECKING:
    from app import App  # noqa: F401


class InstallerBuilder(Service["App"]):
    """Builds the Windows installer with Inno Setup, from the project folder."""

    SCRIPT = Path("installer.iss")
    RESULTS = Path("dist") / "installer"
    PROJECT = Path("pyproject.toml")

    desktop: Inject[WorkbenchDesktop]

    def build(self) -> Path:
        # First, so that a missing compiler shows before the long packaging.
        compiler = self.compiler()
        version = tomllib.loads(self.PROJECT.read_text(encoding="utf-8"))["project"]["version"]
        self.desktop.package()
        done = subprocess.run(
            # The short options, which Inno Setup 6 knows too: GitHub's Windows runners have it.
            [compiler, "/Qp", f"/DAppVersion={version}", str(self.SCRIPT)],
            check=False,
        )
        if done.returncode != 0:
            raise RuntimeError(f"Inno Setup failed with exit code {done.returncode}.")
        return self.RESULTS / f"PlumblineSetup-{version}.exe"

    def compiler(self) -> str:
        """The newest installed Inno Setup, which does not add itself to PATH."""
        if found := shutil.which("iscc"):
            return found
        folders = [os.environ.get(name) for name in ("ProgramFiles", "ProgramFiles(x86)")]
        if local := os.environ.get("LOCALAPPDATA"):
            folders.append(str(Path(local) / "Programs"))
        compilers = [
            path
            for folder in folders
            if folder
            for path in Path(folder).glob("Inno Setup */ISCC.exe")
        ]
        if not compilers:
            raise RuntimeError("Inno Setup was not found. Install it from https://jrsoftware.org/isdl.php.")
        return str(max(compilers, key=lambda path: int(path.parent.name.split()[-1])))
