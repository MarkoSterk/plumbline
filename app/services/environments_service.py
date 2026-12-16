from typing import TYPE_CHECKING

from patera import Service
from patera.injectable import Inject

from app.exceptions.invalid_change import InvalidChange
from app.exceptions.missing_item import MissingItem
from app.models import Environment
from app.repositories.environments_repository import EnvironmentsRepository
from app.schemas.environment import EnvironmentInput
from app.schemas.variable import Variable

from .workspaces_service import WorkspacesService

if TYPE_CHECKING:
    from app import App  # noqa: F401


class EnvironmentsService(Service["App"]):
    environments: Inject[EnvironmentsRepository]
    workspaces: Inject[WorkspacesService]

    async def get(self, environment_id: int) -> Environment:
        environment = await self.environments.get(environment_id)
        if environment is None:
            raise MissingItem("environment", environment_id)
        return environment

    async def create(self, data: EnvironmentInput) -> Environment:
        await self.workspaces.get(data.workspace_id)
        return await self.environments.create_and_flush(
            **data.model_dump(mode="json"), is_global=False
        )

    async def update(self, environment_id: int, data: EnvironmentInput) -> Environment:
        """Saves the environment; another workspace takes it there."""
        environment = await self.get(environment_id)
        if environment.workspace_id != data.workspace_id:
            if environment.is_global:
                raise InvalidChange("The globals stay in their workspace.")
            await self.workspaces.get(data.workspace_id)
            environment.workspace_id = data.workspace_id
        if not environment.is_global:
            environment.name = data.name
        environment.variables = data.model_dump(mode="json")["variables"]
        await self.environments.flush()
        return environment

    async def ordered(self, workspace_id: int) -> list[Environment]:
        """The globals first, then the environments."""
        return await self.environments.ordered(workspace_id)

    async def set_globals(self, workspace_id: int, variables: list[Variable]) -> None:
        globals_, *_ = await self.ordered(workspace_id)
        globals_.variables = [row.model_dump(mode="json") for row in variables]
        await self.environments.flush()

    async def delete(self, environment_id: int) -> None:
        environment = await self.get(environment_id)
        if environment.is_global:
            raise InvalidChange("The globals cannot be deleted, only emptied.")
        await self.environments.delete(environment)
        await self.environments.flush()
