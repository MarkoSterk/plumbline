import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from patera.testing import PateraTestClient

from .target_server import TargetServer

# "patera test" loads this too; plain "pytest" needs it before App is built.
load_dotenv(Path(__file__).parent.parent / ".env.test", override=True)


@pytest.fixture
def target():
    """A small API on this computer for the application to send requests to."""
    with TargetServer() as server:
        yield server


@pytest.fixture
async def client(tmp_path, monkeypatch):
    """A client of a fresh application with its own migrated database."""
    from app import App

    monkeypatch.setitem(
        os.environ,
        "PATERA_WORKBENCH_DB__DATABASE_URI",
        f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
    )
    migrator = App(cli_mode=True).extensions["workbench"].migrations
    await migrator._cli_controller.migrate()
    async with PateraTestClient(App()) as test_client:
        yield test_client
