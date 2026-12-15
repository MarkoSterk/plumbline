import re
from urllib.parse import quote


class DownloadName:
    @staticmethod
    def disposition(name: str, suffix: str) -> str:
        """A Content-Disposition value that saves a file named after ``name``."""
        safe = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", name).strip(" .-") or "export"
        return f"attachment; filename*=UTF-8''{quote(safe + suffix)}"
