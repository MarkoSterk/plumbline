from pydantic import BaseModel, Field


class HttpSenderConfig(BaseModel):
    USER_AGENT: str = Field(description="Sent unless a request sets its own.")
    MAX_RESPONSE_BYTES: int = Field(
        ge=1024, description="Longer response bodies are cut off here."
    )
    USE_SYSTEM_PROXY: bool = Field(
        description="Follow HTTP_PROXY, NO_PROXY and similar environment variables."
    )
