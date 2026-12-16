from pathlib import Path

import pytest
from dotenv import load_dotenv
from patera.testing import PateraTestClient

# "patera test" loads this too; plain "pytest" needs it before App is built.
load_dotenv(Path(__file__).parent.parent / ".env.test", override=True)


@pytest.fixture
async def client():
    """A client of a fresh shop with the sample data."""
    from app import App

    async with PateraTestClient(App()) as test_client:
        yield test_client
