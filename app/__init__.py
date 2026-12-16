from collections.abc import Sequence
from typing import Any

from patera import BaseExtension, Patera, app

from .config import Config
from .databases import Databases
from .extensions.workbench_desktop import WorkbenchDesktop
from .services.schema_guard import SchemaGuard


@app(__name__, configs=Config)
class App(Patera[Config]):
    """Plumbline, a local API workbench."""

    app_extensions: Sequence[type[BaseExtension[Any, Any]]] = [Databases, SchemaGuard, WorkbenchDesktop]
