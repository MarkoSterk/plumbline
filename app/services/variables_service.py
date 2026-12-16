from typing import TYPE_CHECKING, Any

from patera import Service
from patera.injectable import Inject

from app.domain.exchange_places import ExchangePlaces
from app.domain.variable_scope import VariableScope
from app.exceptions.missing_item import MissingItem
from app.models import Collection, Environment
from app.repositories.collections_repository import CollectionsRepository
from app.repositories.environments_repository import EnvironmentsRepository
from app.schemas.draft import VariableScopeName
from app.schemas.exchange import ExchangeContext
from app.schemas.variable import Variable

if TYPE_CHECKING:
    from app import App  # noqa: F401


class VariablesService(Service["App"]):
    """Reads variables for an exchange and stores captured values."""

    collections: Inject[CollectionsRepository]
    environments: Inject[EnvironmentsRepository]

    async def places(self, context: ExchangeContext) -> ExchangePlaces:
        environment = collection = None
        if context.environment_id is not None:
            environment = await self.environments.get(context.environment_id)
        if context.collection_id is not None:
            collection = await self.collections.get(context.collection_id)
        # A request only sees what is in its own workspace.
        workspace_id = context.workspace_id
        globals_ = await self.environments.global_environment(workspace_id)
        if globals_ is None:
            raise MissingItem("workspace", workspace_id)
        if environment and environment.workspace_id != workspace_id:
            environment = None
        if collection and collection.workspace_id != workspace_id:
            collection = None
        return ExchangePlaces(
            globals=globals_, environment=environment, collection=collection
        )

    def scope(self, places: ExchangePlaces) -> VariableScope:
        """The environment wins over the collection, which wins over globals."""
        return VariableScope(
            *(
                self.values(place.variables)
                for place in (places.environment, places.collection, places.globals)
                if place is not None
            )
        )

    @staticmethod
    def values(rows: list[dict[str, Any]]) -> dict[str, str]:
        variables = [Variable.model_validate(row) for row in rows]
        return {
            variable.key.strip(): variable.value
            for variable in variables
            if variable.enabled and variable.key.strip()
        }

    async def store(
        self, places: ExchangePlaces, scope: VariableScopeName, name: str, value: str
    ) -> None:
        """Sets a variable; raises LookupError when there is no such place."""
        place: Environment | Collection | None
        match scope:
            case VariableScopeName.ENVIRONMENT:
                place = places.environment
            case VariableScopeName.COLLECTION:
                place = places.collection
            case VariableScopeName.GLOBAL:
                place = places.globals
        if place is None:
            raise LookupError(f"No {scope.value} is selected to store it in")

        rows = [dict(row) for row in place.variables]
        for row in rows:
            if row.get("key") == name:
                row.update(value=value, enabled=True)
                break
        else:
            rows.append(Variable(key=name, value=value).model_dump(mode="json"))
        place.variables = rows
