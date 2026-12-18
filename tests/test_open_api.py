import json

import pytest
from patera import HttpStatus

from app.utils.document_text import DocumentText
from app.utils.open_api_reader import OpenApiReader
from app.utils.open_api_schemas import OpenApiSchemas

from .api_steps import ApiSteps
from .open_api_document import OPEN_API_DOCUMENT


async def drafts(client) -> dict[str, dict]:
    overview = await ApiSteps.contents(client)
    return {
        row["name"]: (await client.get(f"/api/requests/{row['id']}")).json()["draft"]
        for row in overview["requests"]
    }


async def test_importing_an_api_by_its_url(client, target):
    result = await ApiSteps.create(
        client, "/api/imports", content=f" {target.url}/openapi/specs.json\n"
    )
    assert result["kind"] == "api" and result["name"] == "Pet store"
    assert (result["collections"], result["requests"]) == (2, 5)
    assert any("token" in warning for warning in result["warnings"])
    assert any("'photo'" in warning for warning in result["warnings"])

    collections = (await ApiSteps.contents(client))["collections"]
    assert [row["name"] for row in collections] == ["Pets", "Pet store"]
    pets = collections[0]
    assert pets["description"] == "All about pets"
    assert pets["auth"]["type"] == "bearer" and pets["auth"]["token"] == "{{token}}"
    values = {row["key"]: row["value"] for row in pets["variables"]}
    assert values == {"base_url": f"{target.url}/v1", "pet_id": "1"}

    found = await drafts(client)
    listing = found["List pets"]
    assert (listing["method"], listing["url"]) == ("GET", "{{base_url}}/pets")
    assert listing["auth"]["type"] == "inherit"
    assert [
        (row["key"], row["value"], row["enabled"]) for row in listing["params"]
    ] == [
        ("kind", "cat", True),
        ("page", "2", False),
    ]
    (header,) = listing["headers"]
    assert header["key"] == "X-Trace" and not header["enabled"]
    assert header["description"] == "uuid. For the logs"

    add = found["Add a pet"]
    assert add["method"] == "POST" and add["body"]["mode"] == "json"
    assert json.loads(add["body"]["json_text"]) == {
        "name": "stringxx",
        "age": 3,
        "weight": 0.25,
        "born": "2026-01-01",
        "parent": None,
        "children": [],
        "collar": {"color": "red"},
    }
    assert "- name: string, required" in add["description"]
    assert "- age: integer. In years." in add["description"]
    assert "- collar.color: one of red, blue" in add["description"]

    assert found["Remove a pet"]["url"] == "{{base_url}}/pets/{{pet_id}}"
    photo = found["Set the photo"]["body"]
    assert photo["mode"] == "form_data"
    assert [row["is_file"] for row in photo["form_data"]] == [False, True]

    login = found["login"]
    assert login["auth"]["type"] == "none"
    assert login["body"]["mode"] == "urlencoded"
    rows = [(row["key"], row["value"]) for row in login["body"]["urlencoded"]]
    assert rows == [("user", "ada"), ("remember", "false")]


async def test_imported_requests_can_be_sent(client, target):
    await ApiSteps.create(client, "/api/imports", content=target.url)
    overview = await ApiSteps.contents(client)
    row = next(item for item in overview["requests"] if item["name"] == "Remove a pet")
    draft = (await client.get(f"/api/requests/{row['id']}")).json()["draft"]
    result = await ApiSteps.send(client, draft, collection_id=row["collection_id"])
    assert result["unresolved"] == ["token"]
    echoed = ApiSteps.echoed(result)
    assert (echoed["method"], echoed["path"]) == ("DELETE", "/v1/pets/1")


async def test_importing_again_keeps_the_first_collections(client):
    for _ in range(3):
        await ApiSteps.create(
            client, "/api/imports", content=json.dumps(OPEN_API_DOCUMENT)
        )
    collections = (await ApiSteps.contents(client))["collections"]
    names = [row["name"] for row in collections if row["name"].startswith("Pets")]
    assert names == ["Pets", "Pets (Pet store)", "Pets (Pet store) 2"]


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("/missing", "status 404"),
        ("/binary", "not a JSON or YAML file"),
        ("/echo", "not an OpenAPI document"),
    ],
)
async def test_addresses_without_a_document(client, target, path, message):
    response = await client.post(
        "/api/imports", json={"content": target.url + path, "workspace_id": 1}
    )
    assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY
    assert message in response.json()["detail"]


@pytest.mark.parametrize(
    "document",
    [
        {"swagger": "2.0", "paths": {}},
        {"openapi": "3.1.0", "paths": {}},
        {"openapi": "3.1.0", "paths": [], "info": "x", "tags": 1, "components": []},
    ],
)
async def test_documents_without_usable_requests_are_refused(client, document):
    response = await client.post(
        "/api/imports", json={"content": json.dumps(document), "workspace_id": 1}
    )
    assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY


def test_documents_from_a_file_need_an_address():
    reader = OpenApiReader(OPEN_API_DOCUMENT)
    assert reader.collections()[0].variables[0].value == ""
    assert any("base_url" in warning for warning in reader.warnings)
    servers = [
        {
            "url": "https://{place}.example.com/v2/",
            "variables": {"place": {"default": "eu"}},
        }
    ]
    reader = OpenApiReader({**OPEN_API_DOCUMENT, "servers": servers})
    assert reader.collections()[0].variables[0].value == "https://eu.example.com/v2"


@pytest.mark.parametrize(
    ("schema", "example"),
    [
        ({"type": "integer", "minimum": 5}, 5),
        ({"type": "integer", "exclusiveMinimum": 5}, 6),
        ({"type": "integer", "minimum": 5, "exclusiveMinimum": True}, 6),
        ({"type": "integer", "maximum": -2}, -2),
        ({"type": "integer", "multipleOf": 10}, 10),
        ({"type": ["null", "string"], "maxLength": 3}, "str"),
        ({"type": "boolean", "default": True}, True),
        ({"oneOf": [{"type": "null"}, {"const": "x"}]}, "x"),
        ({"type": "array", "items": {"type": "integer"}, "default": []}, [1]),
        ({"examples": [[1, 2]]}, [1, 2]),
        ({}, None),
        (True, None),
    ],
)
def test_example_values(schema, example):
    assert OpenApiSchemas({}).example(schema) == example


#: Written by hand, with the shortcuts that YAML allows and JSON does not.
YAML_DOCUMENT = """\
# A comment
openapi: 3.1
info:
  title: Birthdays
paths:
  /people:
    post:
      summary: Add a person
      requestBody:
        content:
          application/json:
            example:
              name: Ada
              born: 2026-01-01
              tags: [a, b]
      responses:
        201:
          description: Added
"""


async def test_importing_an_api_in_yaml_by_its_url(client, target):
    result = await ApiSteps.create(
        client, "/api/imports", content=f"{target.url}/openapi/specs.yaml"
    )
    assert result["kind"] == "api" and result["name"] == "Pet store"
    assert (result["collections"], result["requests"]) == (2, 5)
    found = await drafts(client)
    assert found["List pets"]["url"] == "{{base_url}}/pets"
    assert json.loads(found["Add a pet"]["body"]["json_text"])["born"] == "2026-01-01"


async def test_importing_a_pasted_api_in_yaml(client):
    result = await ApiSteps.create(
        client, "/api/imports", content="\ufeff" + YAML_DOCUMENT
    )
    assert (result["kind"], result["name"], result["requests"]) == (
        "api",
        "Birthdays",
        1,
    )
    body = (await drafts(client))["Add a person"]["body"]
    assert json.loads(body["json_text"]) == {
        "name": "Ada",
        "born": "2026-01-01",
        "tags": ["a", "b"],
    }


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("name: Pets\nvalues: []", "The YAML is not an OpenAPI document."),
        ("swagger: '2.0'\npaths: {}", "version 3"),
        ("just some words", "neither a cURL command, a URL nor a JSON or YAML"),
        ("a: [b", "neither a cURL command, a URL nor a JSON or YAML"),
    ],
)
async def test_yaml_that_cannot_be_imported(client, content, message):
    response = await client.post(
        "/api/imports", json={"content": content, "workspace_id": 1}
    )
    assert response.status_code == HttpStatus.UNPROCESSABLE_ENTITY
    assert message in response.json()["detail"]


def test_yaml_values_get_the_types_of_json():
    content, kind = DocumentText.parse(
        "responses:\n  200: ok\n  true: yes\n  ~: none\n"
        "when: 2026-01-01T12:00:00Z\nraw: !!binary aGk=\nset: !!set {a}"
    )
    assert kind == DocumentText.YAML
    assert content == {
        "responses": {"200": "ok", "true": True, "null": "none"},
        "when": "2026-01-01T12:00:00Z",
        "raw": "aGk=",
        "set": ["a"],
    }
    assert DocumentText.parse('{"openapi": "3.0.0"}')[1] == DocumentText.JSON


@pytest.mark.parametrize(
    "text",
    [
        "a: &a [*a]",
        "\n".join(
            ["l0: &l0 [x, x, x, x, x, x, x, x, x, x]"]
            + [f"l{i}: &l{i} [{', '.join([f'*l{i - 1}'] * 10)}]" for i in range(1, 9)]
        ),
        "- a\n- b",
    ],
)
def test_yaml_that_is_refused(text):
    with pytest.raises(ValueError):
        DocumentText.parse(text)
