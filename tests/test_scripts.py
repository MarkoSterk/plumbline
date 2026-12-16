import asyncio
import json

from app.schemas.draft import AuthType
from app.utils.check_evaluator import CheckEvaluator
from app.utils.curl_command import CurlCommand
from patera import HttpStatus

from .api_steps import ApiSteps


def python(code, **more):
    return {"language": "python", "python": code, **more}


async def test_python_tests_see_the_response(client, target):
    code = """
import math
print("status", response.status)
with test("token"):
    assert response.json()["token"] == "t-123"
    assert response.headers["Content-Type"] == "application/json"
    assert "set-cookie" in response.headers and response.time > 0
with test("wrong"):
    assert response.status == 201
with test("message"):
    assert False, "because"
with test("error"):
    response.json()["nope"]
"""
    draft = {"url": f"{target.url}/login", "tests": python(code)}
    result = await ApiSteps.send(client, draft)
    tests = result["tests"]
    assert tests["output"] == "status 200\n"
    assert [(r["label"], r["passed"], r["actual"]) for r in tests["results"]] == [
        ("token", True, ""),
        ("wrong", False, "Line 9: assert response.status == 201"),
        ("message", False, "Line 11: because"),
        ("error", False, "Line 13: KeyError: 'nope'"),
    ]
    entry = (await client.get(f"/api/history/{result['history_id']}")).json()
    assert entry["result"]["tests"] == tests


async def test_python_tests_that_do_not_finish_well(client, target):
    async def only_result(code, **more):
        draft = {"url": f"{target.url}/echo", "tests": python(code, **more)}
        tests = (await ApiSteps.send(client, draft))["tests"]
        return tests and tests["results"][0]

    assert (await only_result("assert response.status == 200"))["passed"]
    assert (await only_result("x ="))["actual"].startswith("Line 1: ")
    assert not (await only_result("import sys; sys.exit()"))["passed"]
    assert not (await only_result("import os; os._exit(0)"))["passed"]
    assert "Stopped after" in (await only_result("while True: pass"))["actual"]
    assert await only_result("x =", enabled=False) is None


async def test_results_of_javascript_tests_are_kept(client, target):
    tests = {"language": "javascript", "javascript": "test('a', () => {})"}
    draft = {"url": f"{target.url}/echo", "tests": tests}
    result = await ApiSteps.send(client, draft)
    assert result["tests"] is None
    path = f"/api/history/{result['history_id']}"
    report = {"results": [{"label": "a", "passed": True, "actual": ""}], "output": "x"}
    response = await client.put(f"{path}/tests", json=report)
    assert response.status_code == HttpStatus.NO_CONTENT
    assert (await client.get(path)).json()["result"]["tests"] == report
    response = await client.put("/api/history/999/tests", json=report)
    assert response.status_code == HttpStatus.NOT_FOUND


async def test_imported_python_tests_are_off(client):
    collection = await ApiSteps.create(client, "/api/collections", name="C")
    for name, tests in (
        ("P", python("print(1)")),
        ("J", {"language": "javascript", "javascript": "1"}),
    ):
        await ApiSteps.create(
            client,
            "/api/requests",
            collection_id=collection["id"],
            name=name,
            draft={"tests": tests},
        )
    file = (await client.get(f"/api/collections/{collection['id']}/export")).json()
    result = await ApiSteps.create(client, "/api/imports", content=json.dumps(file))
    assert len(result["warnings"]) == 1 and "'P'" in result["warnings"][0]
    found = {}
    for row in (await ApiSteps.contents(client))["requests"]:
        if row["collection_id"] == result["id"]:
            request = (await client.get(f"/api/requests/{row['id']}")).json()
            found[row["name"]] = request["draft"]["tests"]["enabled"]
    assert found == {"P": False, "J": True}


async def test_localhost_is_reached_quickly(client, target):
    url = target.url.replace("127.0.0.1", "localhost")
    times = []
    for _ in range(3):
        result = await ApiSteps.send(client, {"url": f"{url}/echo"})
        ApiSteps.echoed(result)
        times.append(result["timing"]["connect"])
    assert min(times) < 150
    result = await ApiSteps.send(client, {"url": "http://localhost:1/"})
    assert result["error"]["kind"] == "connection"


async def test_simultaneous_captures_are_all_kept(client, target):
    environment = await ApiSteps.create(client, "/api/environments", name="E")
    await asyncio.gather(
        *(
            ApiSteps.send(
                client,
                {
                    "url": f"{target.url}/login",
                    "captures": [{"property": "token", "variable": f"v{number}"}],
                },
                environment_id=environment["id"],
                run_id=f"run-{number:05}",
            )
            for number in range(20)
        )
    )
    _, found = (await ApiSteps.contents(client))["environments"]
    assert len(found["variables"]) == 20


async def test_plus_signs_in_queries(client, target):
    await client.put(
        "/api/environments/1",
        json={
            "workspace_id": 1,
            "name": "Globals",
            "variables": [{"key": "v", "value": "a+b"}],
        },
    )
    key = {"type": "api_key", "key": "k", "value": "x+y", "placement": "query"}
    draft = {
        "url": f"{target.url}/echo",
        "params": [{"key": "q", "value": "a+b"}, {"key": "v", "value": "{{v}}"}],
        "auth": key,
    }
    echo = ApiSteps.echoed(await ApiSteps.send(client, draft))
    assert echo["path"] == "/echo?q=a+b&v=a%2Bb&k=x%2By"


def test_numbers_are_compared_exactly():
    assert not CheckEvaluator.same("9007199254740993", "9007199254740992")
    assert CheckEvaluator.same("1.0", "1") and CheckEvaluator.same("1e3", "1000")
    assert not CheckEvaluator.same("1_000", "1000")


def test_curl_from_the_windows_command_prompt():
    draft, warnings = CurlCommand.parse(
        'curl ^"http://localhost:8000/a?x=1^&y=50^%^25^" ^\r\n'
        '  -X ^"PUT^" ^\r\n'
        '  -H ^"Content-Type: application/json^" ^\r\n'
        '  --data-raw ^"^{^\\^"a^\\^":^\\^"it\'s ^^ up^\\^"^}^"'
    )
    assert not warnings
    assert (draft.method, draft.url) == ("PUT", "http://localhost:8000/a")
    assert [(p.key, p.value) for p in draft.params] == [("x", "1"), ("y", "50%25")]
    assert draft.body.json_text == '{"a":"it\'s ^ up"}'
    draft, _ = CurlCommand.parse('curl "http://h/x" ^\n  -H "A: 1"')
    assert draft.url == "http://h/x" and draft.headers[0].value == "1"


def test_curl_options_with_values_are_not_the_url():
    for options in (
        "--max-redirs 5",
        "--proxy-user a:b",
        "-E cert.pem",
        "-D -",
        "--limit-rate=1k",
    ):
        draft, _ = CurlCommand.parse(f"curl {options} http://h/x")
        assert draft.url == "http://h/x", options
    draft, _ = CurlCommand.parse("curl -r 0-99 --oauth2-bearer T http://h/x")
    assert draft.headers[0].value == "bytes=0-99"
    assert draft.auth.type is AuthType.BEARER and draft.auth.token == "T"
