from pathlib import Path

from patera import BaseConfig


class Config(BaseConfig):
    """Application settings. Their values live in ``.env``."""

    BASE_PATH: str = str(Path(__file__).resolve().parent)
