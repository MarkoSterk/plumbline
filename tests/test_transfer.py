import json

import pytest
from app.schemas.draft import BodyMode
from app.utils.curl_command import CurlCommand
from app.utils.json_path import JsonPath
from patera import HttpStatus

from .api_steps import ApiSteps

POSTMAN_FILE = {
    "info": {
        "name": "Pets",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{t}}"}]},
    "variable": [{"key": "base", "value": "http://localhost:8000"}],
    "item": [
        {"name": "Login", "request": "{{base}}/login", "event": [{"listen": "test"}]},
        {
            "name": "Pets",
            "item": [
                {
                    "name": "Add",
                    "request": {
                        "method": "POST",
                        "header": [{"key": "X", "value": "1", "disabled": True}],
                        "url": {
                            "raw": "{{base}}/pets/:id?x=1",
                            "query": [
                                {"key": "x", "value": "1"},
                                {"key": "y", "value": None, "disabled": True},
                            ],
                            "variable": [{"key": "id", "value": "5"}],
                        },
                        "body": {
                            "mode": "raw",
                            "raw": '{"a":1}',
                            "options": {"raw": {"language": "json"}},
                        },
                    },
                }
            ],
        },
    ],
}


async def test_importing_a_postman_collection(client):
    result = await ApiSteps.create(
        client, "/api/imports", content=json.dumps(POSTMAN_FILE)
    )
    assert result["kind"] == "collection"
    assert result["warnings"] == ["Scripts of 'Login' were left out."]
    overview = await ApiSteps.contents(client)
    (collection,) = overview["collections"]
    assert collection["auth"]["token"] == "{{t}}"
    add = next(r for r in overview["requests"] if r["name"] == "Add")
    assert add["folder_id"] == overview["folders"][0]["id"]
    draft = (await client.get(f"/api/requests/{add['id']}")).json()["draft"]
    assert draft["url"] == "{{base}}/pets/5"
    assert [row["enabled"] for row in draft["params"]] == [True, False]
    assert draft["body"]["mode"] == "json"
    assert draft["auth"]["type"] == "inherit"


async def test_export_and_import_keep_everything(client):
    collection = await ApiSteps.create(
        client,
        "/api/collections",
        name="Round/trip",
        variables=[{"key": "pw", "value": "hush", "secret": True}],
    )
    saved = await ApiSteps.create(
        client,
        "/api/requests",
        collection_id=collection["id"],
        name="R",
        draft={
            "method": "PATCH",
            "url": "http://localhost/x",
            "checks": [{"expected": "204"}],
            "captures": [{"property": "a", "variable": "b"}],
        },
    )
    response = await client.get(f"/api/collections/{collection['id']}/export")
    assert response.status_code == HttpStatus.OK
    assert "Round-trip.collection.json" in response.headers["content-disposition"]
    assert "hush" not in response.text
    await ApiSteps.create(client, "/api/imports", content=response.text)

    overview = await ApiSteps.contents(client)
    copy = overview["requests"][1]
    draft = (await client.get(f"/api/requests/{copy['id']}")).json()["draft"]
    assert draft == saved["draft"]

    duplicate = await ApiSteps.create(
        client, f"/api/collections/{collection['id']}/duplicate"
    )
    assert duplicate["name"] == "Round/trip copy"
    assert duplicate["variables"][0]["value"] == "hush"


async def test_environment_files(client):
    environment = await ApiSteps.create(
        client,
        "/api/environments",
        name="Dev",
        variables=[
            {"key": "a", "value": "1"},
            {"key": "s", "value": "x", "secret": True},
        ],
    )
    file = (await client.get(f"/api/environments/{environment['id']}/export")).json()
    assert [row["value"] for row in file["values"]] == ["1", ""]
    result = await ApiSteps.create(client, "/api/imports", content=json.dumps(file))
    assert result["kind"] == "environment"


@pytest.mark.parametrize("content", ["hello", "[]", '{"a": 1}', "curl -X GET"])
async def test_unknown_imports_are_refused(client, content):
    response = await client.post(
        "/api/imports", json={"content": content, "workspace_id": 1}
    )
    assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY


def test_reading_curl_commands():
    draft, warnings = CurlCommand.parse(
        "curl 'http://localhost:8000/a?x=1' \\\n  -H 'Content-Type: application/json'"
        ' -u ada:pw --compressed -kL --data-raw $\'{"n":"it\\\'s \\u00fc"}\''
    )
    assert not warnings
    assert (draft.method, draft.url) == ("POST", "http://localhost:8000/a")
    assert draft.params[0].key == "x"
    assert draft.body.mode is BodyMode.JSON
    assert draft.body.json_text == '{"n":"it\'s ü"}'
    assert draft.auth.password == "pw"
    assert not draft.options.verify_tls and draft.options.follow_redirects

    draft, _ = CurlCommand.parse("curl -XPUT localhost -d a=1 -d b=%20")
    assert draft.method == "PUT"
    assert [row.value for row in draft.body.urlencoded] == ["1", " "]
    draft, warnings = CurlCommand.parse("curl localhost -F doc=@a.txt -F n=1")
    assert draft.body.form_data[0].is_file and len(warnings) == 1


async def test_snippets(client):
    draft = {
        "method": "POST",
        "url": "localhost:8000/a",
        "headers": [{"key": "X", "value": "it's"}],
        "body": {"mode": "json", "json_text": '{"a":1}'},
    }
    codes = {}
    for language in ("curl", "python", "javascript"):
        response = await client.post(
            "/api/exchanges/snippet",
            json={"draft": draft, "workspace_id": 1, "language": language},
        )
        assert response.status_code == HttpStatus.OK
        codes[language] = response.json()["code"]
    parsed, _ = CurlCommand.parse(codes["curl"])
    assert (parsed.method, parsed.url) == ("POST", "http://localhost:8000/a")
    assert parsed.headers[0].value == "it's"
    assert parsed.body.json_text == '{"a":1}'
    compile(codes["python"], "snippet", "exec")
    assert "fetch(" in codes["javascript"]


def test_json_paths():
    data = {"a": [{"b c": None}], "n": 1.5}
    assert JsonPath.read(data, '$.a[0]["b c"]') is None
    assert JsonPath.read(data, "a.length") == 1
    assert JsonPath.read(data, "a.0")
    with pytest.raises(LookupError):
        JsonPath.read(data, "a[3].x")
