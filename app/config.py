from pathlib import Path

from patera import BaseConfig
from patera.desktop import DesktopConfig

from .databases.workbench_db_config import WorkbenchDbConfig
from .middleware.local_only_config import LocalOnlyConfig
from .services.history_config import HistoryConfig
from .services.http_sender_config import HttpSenderConfig
from .services.python_tests_config import PythonTestsConfig
from .services.shared_workspaces_config import SharedWorkspacesConfig


class Config(BaseConfig):
    """Application settings. Their values live in ``.env``."""

    BASE_PATH: str = str(Path(__file__).resolve().parent)

    WORKBENCH_DB: WorkbenchDbConfig
    WORKBENCH_DESKTOP: DesktopConfig
    LOCAL_ONLY_MIDDLEWARE: LocalOnlyConfig
    HTTP_SENDER: HttpSenderConfig
    HISTORY_SERVICE: HistoryConfig
    PYTHON_TESTS_SERVICE: PythonTestsConfig
    SHARED_WORKSPACES_SERVICE: SharedWorkspacesConfig
