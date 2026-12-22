import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class SonarUnavailable(RuntimeError):
    pass


class SonarClient:
    def __init__(self, host_url: str = "", project_key: str = "", token: str = ""):
        self.host_url = host_url.rstrip("/")
        self.project_key = project_key
        self.token = token

    def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        if not self.host_url or not self.project_key:
            raise SonarUnavailable("SonarQube host URL and project key are required")
        url = f"{self.host_url}/api/{path}?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(url)
        if self.token:
            import base64
            credentials = base64.b64encode(f"{self.token}:".encode()).decode()
            request.add_header("Authorization", f"Basic {credentials}")
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                import json
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            raise SonarUnavailable(f"SonarQube authentication/API error: HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise SonarUnavailable("SonarQube service unavailable") from exc

    def quality_gate(self) -> dict[str, Any]:
        data = self._get("qualitygates/project_status", {"projectKey": self.project_key})
        status = data.get("projectStatus", {})
        return {"status": status.get("status"), "conditions": status.get("conditions", [])}

    def issues(self, severities: str = "BLOCKER,CRITICAL,MAJOR") -> dict[str, Any]:
        data = self._get("issues/search", {
            "componentKeys": self.project_key,
            "severities": severities,
            "ps": "100",
        })
        return {"total": data.get("total", 0), "issues": data.get("issues", [])}

    def snapshot(self) -> dict[str, Any]:
        try:
            gate = self.quality_gate()
            issues = self.issues()
            gate_status = gate.get("status")
            return {
                "status": "success" if gate_status in {"OK", "WARN", "ERROR"} else "unavailable",
                "quality_gate": gate,
                "issues": issues,
            }
        except SonarUnavailable as exc:
            return {"status": "unavailable", "message": str(exc)}
