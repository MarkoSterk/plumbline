import hashlib
import json
from typing import Any

from app.domain.workspace_node import WorkspaceNode

from .postman_reader import PostmanReader
from .postman_writer import PostmanWriter


class WorkspaceFingerprint:
    """
    A short text that is the same for workspaces with the same contents. What
    differs between computers does not count: the name, the numbers of attached
    files, and whether someone turned Python tests on.
    """

    @staticmethod
    def of(node: WorkspaceNode, include_secrets: bool = False) -> str:
        collections = [
            PostmanWriter.collection(item, include_secrets) for item in node.collections
        ]
        for collection in collections:
            WorkspaceFingerprint._simplify(collection["item"])
        content = {
            "collections": collections,
            "environments": [
                PostmanWriter.environment(item.name, item.variables, include_secrets)
                for item in sorted(node.environments, key=lambda item: item.name)
            ],
            "globals": PostmanWriter.variables(node.globals, include_secrets),
        }
        text = json.dumps(content, sort_keys=True)
        return hashlib.sha256(text.encode()).hexdigest()

    @staticmethod
    def _simplify(items: list[dict[str, Any]]) -> None:
        for item in items:
            if "item" in item:
                WorkspaceFingerprint._simplify(item["item"])
                continue
            draft = item[PostmanReader.OWN_KEY]
            if draft["tests"]["python"].strip():
                del draft["tests"]["enabled"]
            body = draft["body"]
            body["file"] = body["file"] and body["file"]["name"]
            for field in body["form_data"]:
                field["files"] = [reference["name"] for reference in field["files"]]
