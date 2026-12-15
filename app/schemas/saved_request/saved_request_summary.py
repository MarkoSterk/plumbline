from pydantic import BaseModel, ConfigDict


class SavedRequestSummary(BaseModel):
    """What the collection tree shows of a request."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    collection_id: int
    folder_id: int | None
    name: str
    method: str
    url: str
    position: int
