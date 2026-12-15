from patera import HttpStatus

from .api_steps import ApiSteps


async def collection_with_requests(client, *names):
    collection = await ApiSteps.create(client, "/api/collections", name="Shop")
    requests = [
        await ApiSteps.create(
            client, "/api/requests", collection_id=collection["id"], name=name
        )
        for name in names
    ]
    return collection, requests


async def test_saving_and_reading_a_request(client):
    collection, (request,) = await collection_with_requests(client, "List")
    data = {
        "collection_id": collection["id"],
        "name": "List items",
        "draft": {"method": "POST", "url": "http://localhost/items"},
    }
    response = await client.put(f"/api/requests/{request['id']}", json=data)
    assert response.status_code == HttpStatus.OK
    saved = (await client.get(f"/api/requests/{request['id']}")).json()
    assert saved["name"] == "List items"
    assert (saved["method"], saved["draft"]["method"]) == ("POST", "POST")


async def test_moving_mixes_folders_and_requests(client):
    collection, (first, second) = await collection_with_requests(client, "A", "B")
    place = {"collection_id": collection["id"]}
    folder = await ApiSteps.create(client, "/api/folders", **place, name="F")
    inner = await ApiSteps.create(
        client, "/api/folders", **place, name="G", parent_id=folder["id"]
    )

    async def move(item, **target):
        return await client.post("/api/tree/move", json={"item": item, **target})

    folder_item = {"kind": "folder", "id": folder["id"]}
    response = await move(
        folder_item, **place, before={"kind": "request", "id": second["id"]}
    )
    assert response.status_code == HttpStatus.NO_CONTENT
    overview = await ApiSteps.contents(client)
    positions = {
        item["name"]: item["position"]
        for item in overview["folders"] + overview["requests"]
        if item["name"] != "G"
    }
    assert sorted(positions, key=positions.get) == ["A", "F", "B"]

    response = await move(folder_item, **place, folder_id=inner["id"])
    assert response.status_code == HttpStatus.CONFLICT

    other = await ApiSteps.create(client, "/api/collections", name="Other")
    await move({"kind": "request", "id": first["id"]}, **place, folder_id=inner["id"])
    await move(folder_item, collection_id=other["id"])
    overview = await ApiSteps.contents(client)
    moved = next(r for r in overview["requests"] if r["id"] == first["id"])
    assert moved["collection_id"] == other["id"]
    assert {f["collection_id"] for f in overview["folders"]} == {other["id"]}


async def test_deleting_a_collection_removes_its_contents(client):
    collection, _ = await collection_with_requests(client, "A", "B")
    await ApiSteps.create(
        client, "/api/folders", collection_id=collection["id"], name="F"
    )
    response = await client.delete(f"/api/collections/{collection['id']}")
    assert response.status_code == HttpStatus.NO_CONTENT
    overview = await ApiSteps.contents(client)
    assert overview["collections"] == overview["folders"] == overview["requests"] == []


async def test_globals_cannot_be_deleted(client):
    overview = await ApiSteps.contents(client)
    (globals_,) = overview["environments"]
    assert globals_["is_global"]
    response = await client.delete(f"/api/environments/{globals_['id']}")
    assert response.status_code == HttpStatus.CONFLICT


async def test_missing_and_invalid_input(client):
    response = await client.get("/api/requests/99")
    assert response.status_code == HttpStatus.NOT_FOUND
    response = await client.post("/api/collections", json={"name": ""})
    assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY
    response = await client.post(
        "/api/requests", json={"collection_id": 99, "name": "X"}
    )
    assert response.status_code == HttpStatus.NOT_FOUND


async def test_other_sites_are_refused(client):
    response = await client.get(
        "/api/workspaces", headers={"Origin": "https://evil.example"}
    )
    assert response.status_code == HttpStatus.FORBIDDEN
    assert "access-control-allow-origin" not in response.headers
    response = await client.get("/api/workspaces", headers={"Host": "evil.example"})
    assert response.status_code == HttpStatus.FORBIDDEN
    response = await client.get(
        "/api/workspaces", headers={"Origin": "http://testserver"}
    )
    assert response.status_code == HttpStatus.OK


async def test_page_and_api_description(client):
    page = await client.get("/")
    assert page.status_code == HttpStatus.OK
    assert "Plumbline" in page.text
    specs = (await client.get("/openapi/specs.json")).json()
    send = specs["paths"]["/api/exchanges/"]["post"]
    assert str(HttpStatus.UNPROCESSABLE_ENTITY.value) in send["responses"]


async def test_scripts_are_revalidated(client):
    response = await client.get("/static/js/app.js")
    assert response.status_code == HttpStatus.OK
    assert response.headers["cache-control"] == "no-cache"
    again = await client.get(
        "/static/js/app.js", headers={"If-None-Match": response.headers["etag"]}
    )
    assert again.status_code == HttpStatus.NOT_MODIFIED
