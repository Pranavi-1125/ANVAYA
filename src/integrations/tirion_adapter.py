import shutil
import subprocess
from pathlib import Path
from typing import Any


class TirionUnavailable(RuntimeError):
    pass


class TirionAdapter:
    """Uses the installed Tirion CLI only; no generic model API is substituted."""

    def __init__(self, enabled: bool = False, executable: str = "tirion", timeout_seconds: int = 300):
        self.enabled = enabled
        self.executable = executable
        self.timeout_seconds = timeout_seconds

    def available(self) -> bool:
        return self.enabled and shutil.which(self.executable) is not None

    def status(self) -> dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled", "message": "Tirion integration is disabled"}
        if not self.available():
            return {"status": "unavailable", "message": "Tirion executable was not found"}
        return {"status": "available", "executable": shutil.which(self.executable)}

    def generate_patch(self, repository_path: str | Path, prompt: str) -> dict[str, Any]:
        status = self.status()
        if status["status"] != "available":
            return {
                "status": "skipped",
                "patches": [],
                "diff": "",
                "message": status["message"] if "message" in status else "Tirion unavailable",
            }
        raise TirionUnavailable(
            "Tirion is installed but this project does not assume an undocumented non-interactive CLI contract"
        )
