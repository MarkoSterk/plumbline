import sqlite3
import sys
from contextlib import closing

import pytest
from patera import HttpStatus
from patera.testing import PateraTestClient

from app import App
from app.services.schema_guard import SchemaGuard

from .api_steps import ApiSteps


@pytest.fixture
def database(tmp_path, monkeypatch):
    """The file of a packaged program that was never started before."""
    file = tmp_path / "plumbline.db"
    monkeypatch.setenv("PATERA_WORKBENCH_DB__DATABASE_URI", f"sqlite+aiosqlite:///{file}")
    monkeypatch.setattr(SchemaGuard, "problem", "")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    return file


def run(file, script: str) -> None:
    with closing(sqlite3.connect(file)) as connection:
        connection.executescript(script)


def add_future_migration(file) -> None:
    run(
        file,
        "INSERT INTO pyway_migrations (version, extension, name, checksum) "
        "VALUES ('99.00', 'SQL', 'V99_0__future.sql', 'ABC');",
    )


async def assert_refused() -> None:
    with pytest.raises(Exception):  # noqa: B017, PT011 - how the server passes it on is not ours
        async with PateraTestClient(App()):
            pass
    assert "newer version of Plumbline" in SchemaGuard.problem


async def test_first_start_creates_the_database_without_a_copy(database):
    async with PateraTestClient(App()) as client:
        response = await client.get("/api/workspaces")
        assert response.status_code == HttpStatus.OK
    assert [file.name for file in database.parent.glob("*.db")] == ["plumbline.db"]


async def test_update_keeps_a_copy_of_the_data_from_before(database):
    async with PateraTestClient(App()) as client:
        await ApiSteps.create(client, "/api/collections", name="Mine")
    # Back to how the version before the last migration left it.
    run(
        database,
        """
        DROP INDEX ix_workspaces_shared_file;
        ALTER TABLE workspaces DROP COLUMN shared_file;
        ALTER TABLE workspaces DROP COLUMN shared_digest;
        ALTER TABLE workspaces DROP COLUMN shared_state;
        DELETE FROM pyway_migrations WHERE version = '03.00';
        """,
    )
    async with PateraTestClient(App()) as client:
        contents = await ApiSteps.contents(client)
    assert [c["name"] for c in contents["collections"]] == ["Mine"]

    copy = database.with_name("plumbline-before-update-02.00.db")
    with closing(sqlite3.connect(copy)) as connection:
        assert connection.execute("SELECT name FROM collections").fetchall() == [("Mine",)]
        columns = [row[1] for row in connection.execute("PRAGMA table_info(workspaces)")]
    assert "shared_file" not in columns


async def test_older_version_explains_why_it_does_not_start(database):
    async with PateraTestClient(App()):
        pass
    add_future_migration(database)
    before = database.read_bytes()

    await assert_refused()
    assert "Install the newer version again" in SchemaGuard.problem
    assert "copy from before the update" not in SchemaGuard.problem
    assert database.read_bytes() == before

    copy = database.with_name("plumbline-before-update-03.00.db")
    copy.touch()
    await assert_refused()
    assert str(copy) in SchemaGuard.problem
