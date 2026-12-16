import asyncio
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

from patera import Service
from pydantic import ValidationError

from app.schemas.exchange import CheckResult, ScriptInput, ScriptReport, SendResult

from .python_tests_config import PythonTestsConfig

if TYPE_CHECKING:
    from app import App  # noqa: F401


class PythonTestsService(Service["App", PythonTestsConfig]):
    """
    Runs Python test code in a process of its own, so that an endless loop or
    a crash cannot take the application along. It is not a sandbox: the code
    can do what any program of the user can.
    """

    FOLDER = Path(__file__).parent.parent
    #: Starts the harness without leaving the application's modules importable.
    PROGRAM = (
        "import sys; sys.path.insert(0, sys.argv[1]); "
        "from harness.python_tests import PythonTests; "
        "del sys.path[0]; PythonTests.main()"
    )
    LABEL = "Test code"
    OUTPUT_LIMIT = 20_000

    async def run(self, code: str, result: SendResult) -> ScriptReport:
        if getattr(sys, "frozen", False):
            return self._failed("Python tests need Plumbline to run from its folder.")
        data = ScriptInput(code=code, result=result).model_dump_json().encode()
        # A thread, because not every event loop on Windows can start processes.
        return await asyncio.to_thread(self._run, data)

    def _run(self, data: bytes) -> ScriptReport:
        limit = self.configs.TIMEOUT_SECONDS
        # The application's own settings are of no use to the code.
        environment = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith("PATERA_")
        }
        try:
            done = subprocess.run(
                [sys.executable, "-I", "-X", "utf8", "-c", self.PROGRAM, str(self.FOLDER)],
                input=data,
                capture_output=True,
                timeout=limit,
                cwd=tempfile.gettempdir(),
                env=environment,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired:
            return self._failed(f"Stopped after {limit:g} seconds.")
        except OSError as error:
            return self._failed(f"Python could not be started: {error}")
        try:
            report = ScriptReport.model_validate_json(done.stdout)
        except ValidationError:
            detail = done.stderr.decode(errors="replace").strip()[-500:]
            return self._failed(detail or "The code ended without a result.")
        report.output = report.output[: self.OUTPUT_LIMIT]
        return report

    def _failed(self, message: str) -> ScriptReport:
        return ScriptReport(
            results=[CheckResult(label=self.LABEL, passed=False, actual=message)]
        )
