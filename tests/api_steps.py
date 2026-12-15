import json
from typing import Any

from patera import HttpStatus


class ApiSteps:
    """Steps that several tests share, in the workspace every database starts with."""

    WORKSPACE = 1

    @staticmethod
    async def send(client, draft: dict[str, Any], **context) -> dict[str, Any]:
        response = await client.post(
            "/api/exchanges",
            json={
                "run_id": "run-12345",
                "draft": draft,
                "workspace_id": ApiSteps.WORKSPACE,
                **context,
            },
        )
        assert response.status_code == HttpStatus.OK, response.text
        return response.json()

    @staticmethod
    def echoed(result: dict[str, Any]) -> dict[str, Any]:
        """What the target server received."""
        assert result["error"] is None, result["error"]
        return json.loads(result["response"]["body"])

    @staticmethod
    async def create(client, path: str, **data) -> dict[str, Any]:
        data.setdefault("workspace_id", ApiSteps.WORKSPACE)
        response = await client.post(path, json=data)
        assert response.status_code == HttpStatus.CREATED, response.text
        return response.json()

    @staticmethod
    async def contents(client, workspace_id: int = WORKSPACE) -> dict[str, Any]:
        response = await client.get(f"/api/workspaces/{workspace_id}")
        assert response.status_code == HttpStatus.OK, response.text
        return response.json()
