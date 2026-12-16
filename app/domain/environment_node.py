from dataclasses import dataclass, field

from app.schemas.variable import Variable


@dataclass
class EnvironmentNode:
    """An environment, apart from the database."""

    name: str
    variables: list[Variable] = field(default_factory=list)
