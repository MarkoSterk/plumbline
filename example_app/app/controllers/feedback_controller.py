from typing import TYPE_CHECKING

from patera import HttpStatus, MediaType, Request, Response
from patera.controller import (
    Controller,
    Descriptor,
    RequestBody,
    consumes,
    get,
    open_api_docs,
    path,
    post,
    produces,
)
from patera.injectable import Inject

from app.schemas.feedback import FeedbackInput, FeedbackResponse
from app.services.feedback_service import FeedbackService

if TYPE_CHECKING:
    from app import App  # noqa: F401


@path("/api/feedback", tags=["Feedback"])
class FeedbackController(Controller["App"]):
    feedback: Inject[FeedbackService]

    @get("/")
    @produces(MediaType.APPLICATION_JSON, HttpStatus.OK)
    async def index(self, req: Request) -> Response[list[FeedbackResponse]]:
        """List feedback"""
        return req.res.json(self.feedback.all())

    @post("/")
    @consumes(MediaType.APPLICATION_X_WWW_FORM_URLENCODED)
    @produces(MediaType.APPLICATION_JSON, HttpStatus.CREATED)
    @open_api_docs(
        Descriptor(HttpStatus.UNSUPPORTED_MEDIA_TYPE, "Expected a URL-encoded form"),
        Descriptor(HttpStatus.UNPROCESSABLE_ENTITY, "Invalid feedback"),
    )
    async def create(
        self, req: Request, data: RequestBody[FeedbackInput]
    ) -> Response[FeedbackResponse]:
        """Send feedback"""
        return req.res.json(self.feedback.create(data))
