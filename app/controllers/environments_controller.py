from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    RequestBody,
    consumes,
    delete,
    get,
    open_api_docs,
    path,
    post,
    produces,
    put,
)
from patera.database.sql import transactional
from patera.injectable import Inject

from app.schemas.environment import EnvironmentInput, EnvironmentResponse
from app.services.environments_service import EnvironmentsService
from app.services.transfer_service import TransferService
from app.utils.download_name import DownloadName

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/environments")
class EnvironmentsController(Controller["App"]):
    environments: Inject[EnvironmentsService]
    transfer: Inject[TransferService]

    @post("/")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid environment"),
        Descriptor(HttpStatus.NOT_FOUND, "No such workspace"),
    )
    async def create(
        self, req: Request, data: RequestBody[EnvironmentInput]
    ) -> Response[EnvironmentResponse]:
        environment = await self.environments.create(data)
        return req.res.json(EnvironmentResponse.model_validate(environment))

    @put("/<int:environment_id>")
    @transactional
    @consumes(MediaType.APPLICATION_JSON)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.BAD_REQUEST, "Malformed JSON body"),
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a JSON body"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid environment"),
        Descriptor(HttpStatus.NOT_FOUND, "No such environment or workspace"),
        Descriptor(HttpStatus.CONFLICT, "The globals stay in their workspace"),
    )
    async def update(
        self, req: Request, environment_id: int, data: RequestBody[EnvironmentInput]
    ) -> Response[EnvironmentResponse]:
        environment = await self.environments.update(environment_id, data)
        return req.res.json(EnvironmentResponse.model_validate(environment))

    @delete("/<int:environment_id>")
    @transactional
    @produces(MediaType.NO_CONTENT, HttpStatus.NO_CONTENT)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such environment"),
        Descriptor(HttpStatus.CONFLICT, "The globals cannot be deleted"),
    )
    async def remove(self, req: Request, environment_id: int) -> Response:
        await self.environments.delete(environment_id)
        return req.res.no_content()

    @get("/<int:environment_id>/export")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    @open_api_docs(
        Descriptor(HttpStatus.NOT_FOUND, "No such environment"),
    )
    async def export(self, req: Request, environment_id: int) -> Response:
        """A file in the Postman format, without values of secret variables."""
        environment = await self.environments.get(environment_id)
        content = self.transfer.export_environment(environment)
        disposition = DownloadName.disposition(environment.name, ".environment.json")
        return req.res.json(content).set_header("Content-Disposition", disposition)
