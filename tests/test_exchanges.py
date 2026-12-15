import asyncio
import time

from patera import HttpStatus

from .api_steps import ApiSteps


async def test_query_headers_and_custom_method(client, target):
    result = await ApiSteps.send(
        client,
        {
            "method": "PURGE",
            "url": f"{target.url}/echo?a=1",
            "params": [
                {"key": "q", "value": "x y&z+ü"},
                {"key": "kept", "value": "%20"},
                {"key": "off", "value": "1", "enabled": False},
            ],
            "headers": [{"key": "X-Test", "value": "yes"}],
        },
    )
    echo = ApiSteps.echoed(result)
    assert echo["method"] == "PURGE"
    assert echo["path"] == "/echo?a=1&q=x%20y%26z%2B%C3%BC&kept=%20"
    assert echo["headers"]["x-test"] == "yes"
    assert result["response"]["status"] == HttpStatus.OK
    assert result["timing"]["wait"] > 0
    assert result["history_id"]


async def test_variable_layers_and_unresolved_names(client, target):
    environment = await ApiSteps.create(
        client,
        "/api/environments",
        name="Local",
        variables=[
            {"key": "base", "value": "{{host}}/echo"},
            {"key": "host", "value": target.url},
            {"key": "who", "value": "environment"},
        ],
    )
    collection = await ApiSteps.create(
        client,
        "/api/collections",
        name="C",
        variables=[
            {"key": "who", "value": "collection"},
            {"key": "only", "value": "col"},
        ],
    )
    result = await ApiSteps.send(
        client,
        {
            "url": "{{base}}",
            "params": [{"key": "w", "value": "{{who}}-{{ only }}-{{nope}}"}],
            "headers": [{"key": "X-Id", "value": "{{$uuid}}"}],
        },
        environment_id=environment["id"],
        collection_id=collection["id"],
    )
    echo = ApiSteps.echoed(result)
    assert echo["path"].startswith("/echo?w=environment-col-")
    assert len(echo["headers"]["x-id"]) == 36
    assert result["unresolved"] == ["nope"]


async def test_bodies(client, target):
    url = f"{target.url}/echo"

    async def echo(body):
        draft = {"method": "POST", "url": url, "body": body}
        return ApiSteps.echoed(await ApiSteps.send(client, draft))

    json_echo = await echo({"mode": "json", "json_text": '{"a": 1}'})
    assert json_echo["body"] == '{"a": 1}'
    assert json_echo["headers"]["content-type"] == "application/json"

    form_echo = await echo(
        {"mode": "urlencoded", "urlencoded": [{"key": "a b", "value": "ü&"}]}
    )
    assert form_echo["body"] == "a+b=%C3%BC%26"

    xml_echo = await echo(
        {"mode": "text", "text": "<a/>", "text_type": "application/xml"}
    )
    assert xml_echo["headers"]["content-type"] == "application/xml"

    graphql_echo = await echo(
        {"mode": "graphql", "graphql_query": "{me}", "graphql_variables": '{"x":1}'}
    )
    assert graphql_echo["body"] == '{"query": "{me}", "variables": {"x": 1}}'


async def test_files_in_forms_and_as_body(client, target):
    upload = await client.post(
        "/api/files", files={"file": ("a.txt", b"content!", "text/plain")}
    )
    assert upload.status_code == HttpStatus.CREATED, upload.text
    reference = {"id": upload.json()["id"], "name": "a.txt"}
    again = await client.post(
        "/api/files", files={"file": ("a.txt", b"content!", "text/plain")}
    )
    assert again.json()["id"] == reference["id"]

    url = f"{target.url}/echo"
    form = {
        "mode": "form_data",
        "form_data": [
            {"key": "note", "value": "hi"},
            {"key": "doc", "is_file": True, "files": [reference]},
        ],
    }
    echo = ApiSteps.echoed(
        await ApiSteps.send(client, {"method": "POST", "url": url, "body": form})
    )
    assert echo["headers"]["content-type"].startswith("multipart/form-data; boundary=")
    assert 'name="doc"; filename="a.txt"' in echo["body"]
    assert "content!" in echo["body"] and "hi" in echo["body"]

    binary = {"mode": "binary", "file": reference}
    echo = ApiSteps.echoed(
        await ApiSteps.send(client, {"method": "PUT", "url": url, "body": binary})
    )
    assert echo["body"] == "content!"

    missing = {"mode": "binary", "file": {"id": 999, "name": "gone.txt"}}
    result = await ApiSteps.send(client, {"url": url, "body": missing})
    assert result["error"]["kind"] == "invalid"


async def test_credentials_are_inherited_and_hidden_in_history(client, target):
    collection = await ApiSteps.create(
        client,
        "/api/collections",
        name="C",
        auth={"type": "basic", "username": "ada", "password": "pw"},
    )
    outer = await ApiSteps.create(
        client,
        "/api/folders",
        collection_id=collection["id"],
        name="Outer",
        auth={"type": "bearer", "token": "from-folder"},
    )
    inner = await ApiSteps.create(
        client,
        "/api/folders",
        collection_id=collection["id"],
        parent_id=outer["id"],
        name="Inner",
    )
    draft = {"url": f"{target.url}/echo"}
    place = {"collection_id": collection["id"]}

    result = await ApiSteps.send(client, draft, **place)
    echo = ApiSteps.echoed(result)
    assert echo["headers"]["authorization"] == "Basic YWRhOnB3"
    result = await ApiSteps.send(client, draft, **place, folder_id=inner["id"])
    echo = ApiSteps.echoed(result)
    assert echo["headers"]["authorization"] == "Bearer from-folder"

    entry = (await client.get(f"/api/history/{result['history_id']}")).json()
    sent = {h["name"].lower(): h["value"] for h in entry["result"]["sent"]["headers"]}
    assert sent["authorization"] == "(hidden)"

    key = {"type": "api_key", "key": "k", "value": "s3cret", "placement": "query"}
    result = await ApiSteps.send(client, {**draft, "auth": key})
    assert ApiSteps.echoed(result)["path"] == "/echo?k=s3cret"
    assert "s3cret" not in result["sent"]["url"]
    entry = (await client.get(f"/api/history/{result['history_id']}")).json()
    assert "s3cret" not in entry["url"]


async def test_checks_and_captures_feed_the_next_request(client, target):
    environment = await ApiSteps.create(client, "/api/environments", name="Local")
    result = await ApiSteps.send(
        client,
        {
            "url": f"{target.url}/login",
            "checks": [
                {"source": "status", "operator": "equals", "expected": "200"},
                {
                    "source": "json",
                    "property": "user.ids[1]",
                    "operator": "greater_than",
                    "expected": "7",
                },
                {"source": "header", "property": "x-nope", "operator": "exists"},
            ],
            "captures": [
                {"property": "token", "variable": "token"},
                {"property": "missing", "variable": "other"},
                {"property": "token", "variable": "t", "scope": "collection"},
            ],
        },
        environment_id=environment["id"],
    )
    assert [check["passed"] for check in result["checks"]] == [True, True, False]
    assert [bool(item["error"]) for item in result["captured"]] == [False, True, True]

    result = await ApiSteps.send(
        client,
        {
            "url": f"{target.url}/echo",
            "auth": {"type": "bearer", "token": "{{token}}"},
        },
        environment_id=environment["id"],
    )
    echo = ApiSteps.echoed(result)
    assert echo["headers"]["authorization"] == "Bearer t-123"
    assert echo["headers"]["cookie"] == "session=abc"
    assert len((await client.get("/api/cookies")).json()) == 1
    await client.delete("/api/cookies")
    assert (await client.get("/api/cookies")).json() == []


async def test_redirects_binary_bodies_and_error_statuses(client, target):
    result = await ApiSteps.send(client, {"url": f"{target.url}/redirect"})
    assert result["response"]["redirects"][0]["status"] == HttpStatus.FOUND
    assert result["response"]["url"].endswith("/echo")

    draft = {
        "url": f"{target.url}/redirect",
        "options": {"follow_redirects": False},
    }
    result = await ApiSteps.send(client, draft)
    assert result["response"]["status"] == HttpStatus.FOUND

    result = await ApiSteps.send(client, {"url": f"{target.url}/binary"})
    assert result["response"]["body_encoding"] == "base64"
    result = await ApiSteps.send(client, {"url": f"{target.url}/missing"})
    assert result["response"]["status"] == HttpStatus.NOT_FOUND


async def test_failures_are_explained(client, target):
    result = await ApiSteps.send(client, {"url": "127.0.0.1:1/x"})
    assert result["error"]["kind"] == "connection"
    assert "127.0.0.1:1" in result["error"]["message"]
    result = await ApiSteps.send(client, {"url": "ftp://example.test/"})
    assert result["error"]["kind"] == "invalid"
    result = await ApiSteps.send(client, {"url": ""})
    assert result["error"]["kind"] == "invalid"
    bad_header = [{"key": "Bad Name", "value": "x"}]
    result = await ApiSteps.send(
        client, {"url": f"{target.url}/echo", "headers": bad_header}
    )
    assert result["error"]["kind"] == "invalid"
    result = await ApiSteps.send(
        client, {"url": f"{target.url}/slow", "options": {"timeout_seconds": 0.2}}
    )
    assert result["error"]["kind"] == "timeout"


async def test_cancelling_and_writing_while_a_request_is_running(client, target):
    started = time.perf_counter()
    sending = asyncio.create_task(ApiSteps.send(client, {"url": f"{target.url}/slow"}))
    await asyncio.sleep(0.3)
    # The database is not locked while waiting for the response.
    await ApiSteps.create(client, "/api/collections", name="Meanwhile")
    cancelled = await client.delete("/api/exchanges/run-12345")
    assert cancelled.status_code == HttpStatus.NO_CONTENT
    result = await sending
    assert result["error"]["kind"] == "cancelled"
    assert time.perf_counter() - started < 1.4


async def test_history_is_searchable_limited_and_clearable(client, target):
    for number in range(22):
        await ApiSteps.send(client, {"url": f"{target.url}/echo/{number}"})
    entries = (await client.get("/api/history?workspace_id=1")).json()
    assert len(entries) == 20
    assert entries[0]["url"].endswith("/21")
    found = (
        await client.get(
            "/api/history", params={"search": "/echo/21", "workspace_id": 1}
        )
    ).json()
    assert len(found) == 1
    response = await client.delete(f"/api/history/{found[0]['id']}")
    assert response.status_code == HttpStatus.NO_CONTENT
    response = await client.get(f"/api/history/{found[0]['id']}")
    assert response.status_code == HttpStatus.NOT_FOUND
    await client.delete("/api/history?workspace_id=1")
    assert (await client.get("/api/history?workspace_id=1")).json() == []
