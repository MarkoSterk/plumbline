from typing import Any


class WorkspaceFile:
    """
    The file format for whole workspaces. The collections and environments in
    it are in the Postman format, like the files of a single one.
    """

    VERSION_KEY = "plumbline_workspaces"
    VERSION = 1

    @staticmethod
    def build(workspaces: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            WorkspaceFile.VERSION_KEY: WorkspaceFile.VERSION,
            "workspaces": workspaces,
        }

    @staticmethod
    def is_workspaces(data: Any) -> bool:
        return isinstance(data, dict) and WorkspaceFile.VERSION_KEY in data

    @staticmethod
    def is_supported(data: dict[str, Any]) -> bool:
        return data[WorkspaceFile.VERSION_KEY] == WorkspaceFile.VERSION
