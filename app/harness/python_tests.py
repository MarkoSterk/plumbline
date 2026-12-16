import contextlib
import io
import json
import sys
import traceback
from collections.abc import Generator

from .tested_response import TestedResponse


class PythonTests:
    """Collects a result for every ``with test("name"):`` block."""

    FILE = "<tests>"

    def __init__(self, code: str) -> None:
        self.code = code
        self.results: list[dict[str, Any]] = []

    def add(self, label: str, problem: str = "") -> None:
        self.results.append({"label": label, "passed": not problem, "actual": problem})

    @contextlib.contextmanager
    def test(self, name: str) -> Generator:
        try:
            yield
        except Exception as error:  # noqa: BLE001
            self.add(str(name), self.explain(error))
        else:
            self.add(str(name))

    def explain(self, error: BaseException) -> str:
        if isinstance(error, SyntaxError) and error.filename == self.FILE:
            return f"Line {error.lineno}: {error.msg}"
        kind = type(error).__name__
        text = str(error)
        frames = traceback.extract_tb(error.__traceback__)
        number = next((f.lineno for f in reversed(frames) if f.filename == self.FILE), 0)
        place = f"Line {number}: " if number else ""
        if not isinstance(error, AssertionError):
            return f"{place}{kind}: {text}" if text else f"{place}{kind}"
        # Without a message, the line itself says what was expected.
        return place + (text or self.code.splitlines()[(number or 1) - 1].strip())

    def run(self, response: TestedResponse) -> None:
        names = {"__name__": "__main__", "response": response, "test": self.test}
        try:
            exec(compile(self.code, self.FILE, "exec"), names)  # noqa: S102
        except BaseException as error:  # noqa: BLE001
            self.add("Test code", self.explain(error))
        if not self.results:
            self.add("Test code")

    @staticmethod
    def main() -> None:
        data = json.loads(sys.stdin.buffer.read())
        tests = PythonTests(data["code"])
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            tests.run(TestedResponse(data["result"]))
        report = {"results": tests.results, "output": printed.getvalue()}
        sys.stdout.buffer.write(json.dumps(report).encode())
