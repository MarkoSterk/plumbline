import json
from contextlib import asynccontextmanager

import pytest
from app import App
from patera import HttpStatus
from patera.testing import PateraTestClient

from .api_steps import ApiSteps


@pytest.fixture
def shared(tmp_path, monkeypatch):
    """The path of a shared file that the application is told about."""
    path = tmp_path / "team.plumbline.json"
    monkeypatch.setenv(
        "PATERA_SHARED_WORKSPACES_SERVICE__FILES", json.dumps([str(path)])
    )
    return path


@asynccontextmanager
async def started(tmp_path, monkeypatch):
    """The application from its start, with the database it had before."""
    uri = f"sqlite+aiosqlite:///{tmp_path / 'shared.db'}"
    monkeypatch.setenv("PATERA_WORKBENCH_DB__DATABASE_URI", uri)
    migrator = App(cli_mode=True).extensions["workbench"].migrations
    await migrator._cli_controller.migrate()
    async with PateraTestClient(App()) as client:
        yield client


def request(name, url, **draft):
    return {
        "name": name,
        "request": url,
        "x-plumbline": {"url": url, **draft},
    }


def write(path, *items, token="", host="http://one"):
    workspace = {
        "name": "Team",
        "collections": [{"info": {"name": "Shop"}, "item": list(items)}],
        "environments": [
            {
                "name": "Local",
                "values": [
                    {"key": "host", "value": host},
                    {"key": "token", "value": token, "type": "secret"},
                ],
            }
        ],
        "globals": [],
    }
    content = {"plumbline_workspaces": 1, "workspaces": [workspace]}
    path.write_text(json.dumps(content), encoding="utf-8")


async def outcome(client):
    (found,) = (await client.get("/api/shared-workspaces")).json()
    return found


async def names(client):
    return [row["name"] for row in (await client.get("/api/workspaces")).json()]


async def test_a_changed_file_is_loaded_at_the_start(shared, tmp_path, monkeypatch):
    folder = {"name": "F", "item": [request("Inner", "http://h/i")]}
    write(shared, request("List", "http://h/1"), request("Old", "http://h/o"), folder)
    async with started(tmp_path, monkeypatch) as client:
        first = await outcome(client)
        assert first["status"] == "loaded"
        assert first["warnings"] == ["Enter the secret values in 'Local': token."]
        before = await ApiSteps.contents(client, first["workspace_id"])
        local = before["environments"][1]
        local["variables"][1]["value"] = "my-secret"
        response = await client.put(f"/api/environments/{local['id']}", json=local)
        assert response.status_code == HttpStatus.OK

    async with started(tmp_path, monkeypatch) as client:
        assert (await outcome(client))["status"] == "current"

    folder["item"].append(request("New", "http://h/n"))
    write(shared, folder, request("List", "http://h/2"), host="http://two")
    async with started(tmp_path, monkeypatch) as client:
        second = await outcome(client)
        assert (second["status"], second["copy_name"]) == ("loaded", "")
        assert second["workspace_id"] == first["workspace_id"]
        after = await ApiSteps.contents(client, first["workspace_id"])
        assert await names(client) == ["My workspace", "Team"]
    values = [row["value"] for row in after["environments"][1]["variables"]]
    assert values == ["http://two", "my-secret"]
    assert after["environments"][1]["id"] == local["id"]
    ids = {row["name"]: row["id"] for row in before["requests"]}
    found = {row["name"]: (row["id"], row["url"]) for row in after["requests"]}
    assert set(found) == {"List", "Inner", "New"}
    assert found["List"] == (ids["List"], "http://h/2")
    assert found["Inner"][0] == ids["Inner"]


async def test_local_changes_are_kept_in_a_copy(shared, tmp_path, monkeypatch):
    write(shared, request("List", "http://h/1"))
    async with started(tmp_path, monkeypatch) as client:
        place = (await outcome(client))["workspace_id"]
        (row,) = (await ApiSteps.contents(client, place))["requests"]
        saved = (await client.get(f"/api/requests/{row['id']}")).json()
        saved["draft"]["url"] = "http://mine"
        await client.put(f"/api/requests/{row['id']}", json=saved)

    # An unchanged file leaves the changes alone.
    async with started(tmp_path, monkeypatch) as client:
        assert (await outcome(client))["status"] == "current"
        (row,) = (await ApiSteps.contents(client, place))["requests"]
        assert row["url"] == "http://mine"

        write(shared, request("List", "http://h/2"))
        response = await client.post(f"/api/shared-workspaces/{place}/save")
        assert response.status_code == HttpStatus.CONFLICT
        (second,) = (await client.post("/api/shared-workspaces/refresh")).json()
        assert second["copy_name"] == "Team (my changes)"
        (row,) = (await ApiSteps.contents(client, place))["requests"]
        assert row["url"] == "http://h/2"
        rows = (await client.get("/api/workspaces")).json()
        copy = next(row["id"] for row in rows if row["name"] == second["copy_name"])
        (row,) = (await ApiSteps.contents(client, copy))["requests"]
        assert row["url"] == "http://mine"


async def test_saving_to_the_file(shared, tmp_path, monkeypatch):
    write(shared, request("List", "http://h/1"), token="in-the-file")
    async with started(tmp_path, monkeypatch) as client:
        place = (await outcome(client))["workspace_id"]
        collection = (await ApiSteps.contents(client, place))["collections"][0]
        await ApiSteps.create(
            client, "/api/requests", collection_id=collection["id"], name="Added"
        )
        response = await client.post(f"/api/shared-workspaces/{place}/save")
        assert response.status_code == HttpStatus.OK, response.text
        text = shared.read_text(encoding="utf-8")
        assert "Added" in text and "in-the-file" not in text
        assert [path.name for path in tmp_path.glob("*.tmp")] == []
        response = await client.post("/api/shared-workspaces/1/save")
        assert response.status_code == HttpStatus.CONFLICT
    async with started(tmp_path, monkeypatch) as client:
        assert (await outcome(client))["status"] == "current"



async def test_the_exported_workspace_is_linked(client, shared, tmp_path, monkeypatch):
    await ApiSteps.create(client, "/api/collections", name="Mine")
    shared.write_text((await client.get("/api/workspaces/1/export")).text, "utf-8")
    # The same database, now with the file in the settings.
    async with PateraTestClient(App()) as again:
        found = await outcome(again)
        assert (found["status"], found["workspace_id"]) == ("current", 1)
        assert await names(again) == ["My workspace"]


async def test_new_python_tests_wait_for_approval(shared, tmp_path, monkeypatch):
    def tests(code):
        return {"tests": {"language": "python", "python": code}}

    async def draft(client):
        place = (await outcome(client))["workspace_id"]
        (row,) = (await ApiSteps.contents(client, place))["requests"]
        return (await client.get(f"/api/requests/{row['id']}")).json()

    write(shared, request("R", "http://h/1", **tests("print(1)")))
    async with started(tmp_path, monkeypatch) as client:
        saved = await draft(client)
        assert not saved["draft"]["tests"]["enabled"]
        saved["draft"]["tests"]["enabled"] = True
        await client.put(f"/api/requests/{saved['id']}", json=saved)
    write(shared, request("R", "http://h/2", **tests("print(1)")))
    async with started(tmp_path, monkeypatch) as client:
        saved = await draft(client)
        assert saved["draft"]["url"] == "http://h/2"
        assert saved["draft"]["tests"]["enabled"]
        assert (await outcome(client))["copy_name"] == ""
    write(shared, request("R", "http://h/2", **tests("print(2)")))
    async with started(tmp_path, monkeypatch) as client:
        assert not (await draft(client))["draft"]["tests"]["enabled"]


async def test_unreadable_files_do_not_stop_the_start(shared, tmp_path, monkeypatch):
    async with started(tmp_path, monkeypatch) as client:
        assert (await outcome(client))["message"] == "There is no such file."
    write(shared, request("List", "http://h/1"))
    async with started(tmp_path, monkeypatch) as client:
        place = (await outcome(client))["workspace_id"]
    for text in ("<<<<<<< HEAD", "[]", '{"plumbline_workspaces": 1}'):
        shared.write_text(text, encoding="utf-8")
        async with started(tmp_path, monkeypatch) as client:
            found = await outcome(client)
            assert (found["status"], found["workspace_id"]) == ("failed", place)
            assert len((await ApiSteps.contents(client, place))["requests"]) == 1
            response = await client.post(f"/api/shared-workspaces/{place}/save")
            assert response.status_code == HttpStatus.CONFLICT
            assert shared.read_text(encoding="utf-8") == text
    # A deleted file can be written again.
    shared.unlink()
    async with started(tmp_path, monkeypatch) as client:
        response = await client.post(f"/api/shared-workspaces/{place}/save")
        assert response.status_code == HttpStatus.OK
        assert "http://h/1" in shared.read_text(encoding="utf-8")
