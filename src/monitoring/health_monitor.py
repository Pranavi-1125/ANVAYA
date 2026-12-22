from typing import Any


class HealthMonitor:
    def __init__(self, github_check=None, sonar_check=None):
        self.github_check = github_check
        self.sonar_check = sonar_check

    def check(self) -> dict[str, Any]:
        checks = {"overall": "healthy"}
        if self.github_check:
            try:
                checks["github"] = self.github_check()
            except Exception as exc:
                checks["github"] = {"status": "unhealthy", "error": str(exc)}
        if self.sonar_check:
            try:
                checks["sonar"] = self.sonar_check()
            except Exception as exc:
                checks["sonar"] = {"status": "unavailable", "error": str(exc)}
        if any(value.get("status") == "unhealthy" for value in checks.values() if isinstance(value, dict)):
            checks["overall"] = "degraded"
        return checks
