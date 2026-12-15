from pydantic import BaseModel, Field


class RequestOptions(BaseModel):
    follow_redirects: bool = True
    verify_tls: bool = True
    use_cookies: bool = True
    timeout_seconds: float = Field(
        30, ge=0, le=3600, description="Limit for the whole exchange; 0 for none."
    )
