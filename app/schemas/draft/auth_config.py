from pydantic import BaseModel

from .auth_type import AuthType
from .key_placement import KeyPlacement


class AuthConfig(BaseModel):
    """Credentials of a request, folder or collection; values may hold variables."""

    type: AuthType = AuthType.INHERIT
    token: str = ""
    username: str = ""
    password: str = ""
    key: str = ""
    value: str = ""
    placement: KeyPlacement = KeyPlacement.HEADER
