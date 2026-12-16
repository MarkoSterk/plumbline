from pydantic import BaseModel, Field


class PythonTestsConfig(BaseModel):
    TIMEOUT_SECONDS: float = Field(
        gt=0, description="Python test code that runs longer is stopped."
    )
