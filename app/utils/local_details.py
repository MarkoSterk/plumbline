from app.domain.folder_node import FolderNode
from app.domain.request_node import RequestNode
from app.domain.workspace_node import WorkspaceNode
from app.schemas.draft import RequestDraft
from app.schemas.variable import Variable


class LocalDetails:
    """
    Carries over what a shared file cannot have: values of secret variables,
    attached files, and the decision to run Python tests.
    """

    @staticmethod
    def keep(new: WorkspaceNode, old: WorkspaceNode, warnings: list[str]) -> None:
        """Changes ``new``, the contents of the file, to fit this computer."""
        LocalDetails.secrets(new.globals, old.globals, "the globals", warnings)
        places = {item.name: item.variables for item in old.environments}
        for environment in new.environments:
            LocalDetails.secrets(
                environment.variables,
                places.get(environment.name, []),
                repr(environment.name),
                warnings,
            )
        collections = {item.name: item for item in old.collections}
        for collection in new.collections:
            known = collections.get(collection.name)
            LocalDetails.secrets(
                collection.variables,
                known.variables if known else [],
                repr(collection.name),
                warnings,
            )
            LocalDetails._children(
                collection.children, known.children if known else [], warnings
            )

    @staticmethod
    def secrets(
        new: list[Variable], old: list[Variable], place: str, warnings: list[str]
    ) -> None:
        values = {row.key: row.value for row in old}
        missing = []
        for row in new:
            if row.secret and not row.value:
                row.value = values.get(row.key, "")
                if row.key not in values:
                    missing.append(row.key)
        if missing:
            warnings.append(
                f"Enter the secret values in {place}: {', '.join(missing)}."
            )

    @staticmethod
    def _children(
        new: list[FolderNode | RequestNode],
        old: list[FolderNode | RequestNode],
        warnings: list[str],
    ) -> None:
        remaining = list(old)
        for node in new:
            known = next(
                (
                    item
                    for item in remaining
                    if type(item) is type(node) and item.name == node.name
                ),
                None,
            )
            if known is not None:
                remaining.remove(known)
            if isinstance(node, FolderNode):
                children = known.children if isinstance(known, FolderNode) else []
                LocalDetails._children(node.children, children, warnings)
                continue
            before = known.draft if isinstance(known, RequestNode) else None
            if before is not None:
                LocalDetails._files(node.draft, before)
            if before is not None and before.tests.python == node.draft.tests.python:
                if before.tests.python.strip():
                    node.draft.tests.enabled = before.tests.enabled
            else:
                LocalDetails.pause_python(node, warnings)

    @staticmethod
    def _files(new: RequestDraft, old: RequestDraft) -> None:
        """Files with the same name in the same place are the ones attached here."""
        if new.body.file and old.body.file and new.body.file.name == old.body.file.name:
            new.body.file = old.body.file
        for field in new.body.form_data:
            known = {
                reference.name: reference
                for row in old.body.form_data
                if row.key == field.key
                for reference in row.files
            }
            field.files = [known.get(row.name, row) for row in field.files]

    @staticmethod
    def pause_python(node: RequestNode, warnings: list[str]) -> None:
        """Code from a file must not run on this computer before someone read it."""
        tests = node.draft.tests
        if tests.enabled and tests.python.strip():
            tests.enabled = False
            warnings.append(
                f"The tests of {node.name!r} are turned off, because they contain "
                "Python code. Read it, then turn them on in the Tests tab."
            )
