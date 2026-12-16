import sqlite3
from pathlib import Path

from app import App
from patera import HttpStatus
from patera.testing import PateraTestClient

from .api_steps import ApiSteps


async def filled_workspace(client, name="Work"):
    """A workspace with a nested request, an environment and globals."""
    workspace = await ApiSteps.create(client, "/api/workspaces", name=name)
    place = {"workspace_id": workspace["id"]}
    collection = await ApiSteps.create(
        client, "/api/collections", **place, name="Shop", auth={"type": "none"}
    )
    folder = await ApiSteps.create(
        client, "/api/folders", collection_id=collection["id"], name="Items"
    )
    await ApiSteps.create(
        client,
        "/api/requests",
        collection_id=collection["id"],
        folder_id=folder["id"],
        name="List",
        draft={"url": "{{base}}/items", "checks": [{"expected": "200"}]},
    )
    await ApiSteps.create(
        client,
        "/api/environments",
        **place,
        name="Local",
        variables=[
            {"key": "base", "value": "http://localhost"},
            {"key": "pw", "value": "hush", "secret": True},
        ],
    )
    contents = await ApiSteps.contents(client, workspace["id"])
    globals_ = contents["environments"][0]
    globals_["variables"] = [{"key": "g", "value": "1"}]
    response = await client.put(f"/api/environments/{globals_['id']}", json=globals_)
    assert response.status_code == HttpStatus.OK
    return await ApiSteps.contents(client, workspace["id"])


def outline(contents):
    """What a workspace holds, without ids."""
    return {
        "collections": [c["name"] for c in contents["collections"]],
        "folders": [f["name"] for f in contents["folders"]],
        "requests": [(r["name"], r["url"]) for r in contents["requests"]],
        "environments": [
            (e["name"], e["is_global"], e["variables"])
            for e in contents["environments"]
        ],
    }


async def test_workspaces_keep_their_contents_apart(client):
    work = await filled_workspace(client)
    first = await ApiSteps.contents(client)
    assert first["collections"] == first["folders"] == first["requests"] == []
    assert [row["name"] for row in first["environments"]] == ["Globals"]
    names = [row["name"] for row in (await client.get("/api/workspaces")).json()]
    assert names == ["My workspace", "Work"]

    response = await client.put(f"/api/workspaces/{work['id']}", json={"name": "Job"})
    assert response.status_code == HttpStatus.OK
    assert (await ApiSteps.contents(client, work["id"]))["name"] == "Job"


async def test_sending_uses_only_the_own_workspace(client, target):
    work = await filled_workspace(client)
    draft = {"url": f"{target.url}/echo?g={{{{g}}}}&pw={{{{pw}}}}"}
    local = work["environments"][1]["id"]
    sent = await ApiSteps.send(
        client, draft, workspace_id=work["id"], environment_id=local
    )
    assert sent["sent"]["url"].endswith("?g=1&pw=hush")
    other = await ApiSteps.send(client, draft, environment_id=local)
    assert sorted(other["unresolved"]) == ["g", "pw"]

    async def history(workspace_id):
        response = await client.get(f"/api/history?workspace_id={workspace_id}")
        assert response.status_code == HttpStatus.OK
        return [row["id"] for row in response.json()]

    assert await history(work["id"]) == [sent["history_id"]]
    response = await client.delete(f"/api/history?workspace_id={work['id']}")
    assert response.status_code == HttpStatus.NO_CONTENT
    assert await history(work["id"]) == []
    assert await history(ApiSteps.WORKSPACE) == [other["history_id"]]


async def test_deleting_a_workspace(client):
    work = await filled_workspace(client)
    response = await client.delete(f"/api/workspaces/{work['id']}")
    assert response.status_code == HttpStatus.NO_CONTENT
    for path in (
        f"workspaces/{work['id']}",
        f"collections/{work['collections'][0]['id']}/export",
        f"requests/{work['requests'][0]['id']}",
        f"environments/{work['environments'][0]['id']}/export",
    ):
        response = await client.get(f"/api/{path}")
        assert response.status_code == HttpStatus.NOT_FOUND, path
    response = await client.delete(f"/api/workspaces/{ApiSteps.WORKSPACE}")
    assert response.status_code == HttpStatus.CONFLICT


async def test_moving_between_workspaces(client):
    work = await filled_workspace(client)
    collection, (globals_, local) = work["collections"][0], work["environments"]
    for path, item in (("collections", collection), ("environments", local)):
        response = await client.put(
            f"/api/{path}/{item['id']}",
            json={**item, "workspace_id": ApiSteps.WORKSPACE},
        )
        assert response.status_code == HttpStatus.OK
    first = await ApiSteps.contents(client)
    assert outline(first)["requests"] == [("List", "{{base}}/items")]
    assert [row["name"] for row in first["environments"]] == ["Globals", "Local"]
    assert (await ApiSteps.contents(client, work["id"]))["collections"] == []

    moved = {**globals_, "workspace_id": ApiSteps.WORKSPACE}
    response = await client.put(f"/api/environments/{globals_['id']}", json=moved)
    assert response.status_code == HttpStatus.CONFLICT
    response = await client.put(
        f"/api/collections/{collection['id']}", json={**collection, "workspace_id": 99}
    )
    assert response.status_code == HttpStatus.NOT_FOUND


async def test_exporting_and_importing_a_workspace(client):
    work = await filled_workspace(client)
    path = f"/api/workspaces/{work['id']}/export"
    response = await client.get(path)
    assert response.status_code == HttpStatus.OK
    assert "Work.plumbline.json" in response.headers["content-disposition"]
    assert "hush" not in response.text

    response = await client.get(f"{path}?include_secrets=true")
    result = await ApiSteps.create(client, "/api/imports", content=response.text)
    assert (result["kind"], result["name"]) == ("workspace", "Work 2")
    copy = await ApiSteps.contents(client, result["id"])
    assert outline(copy) == outline(work)
    drafts = []
    for place in (work, copy):
        response = await client.get(f"/api/requests/{place['requests'][0]['id']}")
        drafts.append(response.json()["draft"])
    assert drafts[0] == drafts[1]


async def test_exporting_every_workspace(client):
    await filled_workspace(client)
    response = await client.get("/api/workspaces/export")
    assert response.status_code == HttpStatus.OK
    names = [row["name"] for row in response.json()["workspaces"]]
    assert names == ["My workspace", "Work"]
    await ApiSteps.create(client, "/api/imports", content=response.text)
    assert len((await client.get("/api/workspaces")).json()) == 4


async def test_a_broken_workspace_file_changes_nothing(client):
    for content in (
        '{"plumbline_workspaces": 2, "workspaces": [{"name": "A"}]}',
        '{"plumbline_workspaces": 1, "workspaces": []}',
        '{"plumbline_workspaces": 1, "workspaces":'
        ' [{"name": "A"}, {"name": "B", "collections": [{"x": 1}]}]}',
    ):
        response = await client.post(
            "/api/imports",
            json={"content": content, "workspace_id": ApiSteps.WORKSPACE},
        )
        assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY
    assert len((await client.get("/api/workspaces")).json()) == 1


async def test_upgrading_keeps_everything(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    uri = f"sqlite+aiosqlite:///{path}"
    monkeypatch.setenv("PATERA_WORKBENCH_DB__DATABASE_URI", uri)
    migrator = App(cli_mode=True).extensions["workbench"].migrations
    await migrator._cli_controller.migrate()

    # Back to the first version, with data in it.
    database = sqlite3.connect(path)
    script = Path(__file__).parent.parent / "app/migrations/V1_0__create_workbench.sql"
    tables = "workspaces history_entries environments saved_requests folders"
    for table in [*tables.split(), "collections", "stored_files"]:
        database.execute(f"DROP TABLE {table}")
    database.executescript(script.read_text())
    database.execute("DELETE FROM pyway_migrations WHERE name NOT LIKE 'V1_0%'")
    database.executescript(
        "INSERT INTO collections (name, auth, variables, created_at)"
        " VALUES ('Old', '{\"type\": \"none\"}', '[]', 1);"
        "INSERT INTO folders (collection_id, name, auth) VALUES (1, 'F', '{}');"
        "INSERT INTO environments (name, variables) VALUES ('Test', '[]');"
    )
    database.close()

    migrator = App(cli_mode=True).extensions["workbench"].migrations
    await migrator._cli_controller.migrate()
    async with PateraTestClient(App()) as client:
        contents = await ApiSteps.contents(client)
    assert contents["name"] == "My workspace"
    found = outline(contents)
    assert (found["collections"], found["folders"]) == (["Old"], ["F"])
    assert [row[0] for row in found["environments"]] == ["Globals", "Test"]
