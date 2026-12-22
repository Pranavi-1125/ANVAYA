import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.core.models import utcnow
from src.reporting.report_templates import markdown_report


class ReportGenerator:
    def __init__(self, output_directory: str | Path = "./reports"):
        self.output_directory = Path(output_directory)
        self.output_directory.mkdir(parents=True, exist_ok=True)

    def generate(self, summary: dict[str, Any], sonar: dict[str, Any] | None = None,
                 morning: bool = False) -> dict[str, Any]:
        started = datetime.fromisoformat(summary["started_at"])
        updated = datetime.fromisoformat(summary["updated_at"])
        agent_payloads = [run.get("result") for run in summary["agents"] if run.get("result")]
        recommendations = []
        for payload in agent_payloads:
            recommendations.extend(payload.get("recommendations", []))
        failed = [
            {"agent": run["agent"], "error": run.get("error") or run.get("result", {}).get("error")}
            for run in summary["agents"]
            if run["status"] == "failed"
        ]
        skipped = [
            {"agent": run["agent"], "reason": (run.get("result") or {}).get("metadata", {}).get("reason")}
            for run in summary["agents"]
            if run["status"] == "skipped"
        ]
        outstanding = [
            recommendation
            for recommendation in recommendations
            if isinstance(recommendation, dict) and recommendation.get("approved") is False
        ]
        quality_gate = (sonar or {}).get("quality_gate", {})
        gate_status = quality_gate.get("status", "UNAVAILABLE")
        final_status = summary["status"]
        if gate_status == "ERROR":
            final_status = "quality_gate_failed"
        report = {
            "execution_id": summary["execution_id"],
            "started_at": summary["started_at"],
            "updated_at": summary["updated_at"],
            "status": final_status,
            "current_stage": summary["current_stage"],
            "duration_seconds": max(0, (updated - started).total_seconds()),
            "repository": summary["metadata"].get("repository"),
            "agents": summary["agents"],
            "findings": summary["findings"],
            "recommendations": recommendations,
            "actions": summary["actions"],
            "failed_operations": failed,
            "skipped_operations": skipped,
            "outstanding_human_approvals": outstanding,
            "quality_gate_status": gate_status,
            "omega": summary.get("omega", {"status": "disabled"}),
            "tirion": summary.get("tirion", {"status": "disabled"}),
            "sonar": sonar or {"status": "unavailable", "message": "SonarQube scan was not performed"},
            "generated_at": utcnow(),
            "report_type": "morning" if morning else "execution",
        }
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        stem = f"{summary['execution_id']}-{timestamp}"
        json_path = self.output_directory / f"{stem}.json"
        markdown_path = self.output_directory / f"{stem}.md"
        json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        markdown_path.write_text(markdown_report(report), encoding="utf-8")
        report["json_path"] = str(json_path)
        report["markdown_path"] = str(markdown_path)
        return report
