import json

from pydantic import ValidationError

from app.domain.environment_node import EnvironmentNode
from app.domain.workspace_node import WorkspaceNode
from app.exceptions.invalid_import import InvalidImport

from .postman_reader import PostmanReader
from .workspace_file import WorkspaceFile


class WorkspaceReader:
    """Reads a file that holds exactly one workspace."""

    @staticmethod
    def read(text: str) -> tuple[WorkspaceNode, list[str]]:
        """The workspace and notes about what was left out; or InvalidImport."""
        try:
            content = json.loads(text)
        except ValueError as error:
            raise InvalidImport(f"The file is not valid JSON: {error}") from None
        if not WorkspaceFile.is_workspaces(content):
            raise InvalidImport("The file is not an exported workspace.")
        if not WorkspaceFile.is_supported(content):
            raise InvalidImport("The file was written by a newer Plumbline.")
        rows = PostmanReader.rows(content.get("workspaces"))
        if len(rows) != 1:
            raise InvalidImport(
                f"A shared file needs exactly one workspace, this one has {len(rows)}."
            )
        (row,) = rows
        node = WorkspaceNode(name=PostmanReader.name(row.get("name"), "Shared"))
        warnings: list[str] = []
        try:
            for collection in PostmanReader.rows(row.get("collections")):
                if not PostmanReader.is_collection(collection):
                    raise InvalidImport("A collection in the file is invalid.")
                found, notes = PostmanReader.collection(collection)
                node.collections.append(found)
                warnings.extend(notes)
            for item in PostmanReader.rows(row.get("environments")):
                name = PostmanReader.name(item.get("name"), "Environment")
                variables = PostmanReader.variables(item.get("values"))
                node.environments.append(EnvironmentNode(name, variables))
            node.globals = PostmanReader.variables(row.get("globals"))
        except ValidationError as error:
            first = error.errors()[0]
            place = ".".join(map(str, first["loc"]))
            raise InvalidImport(
                f"The file has an invalid value at {place}: {first['msg']}"
            ) from None
        return node, warnings
