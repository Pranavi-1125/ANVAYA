def markdown_report(report: dict) -> str:
    lines = [
        "# ANVAYA Execution Report",
        "",
        f"- Execution ID: `{report['execution_id']}`",
        f"- Started: {report['started_at']}",
        f"- Updated: {report['updated_at']}",
        f"- Status: {report['status']}",
        f"- Duration: {report['duration_seconds']:.2f} seconds",
        "",
        "## Agent Status",
    ]
    for agent in report["agents"]:
        lines.append(f"- **{agent['agent']}**: {agent['status']}")
    lines.extend(["", "## Findings"])
    if not report["findings"]:
        lines.append("No findings recorded.")
    else:
        for finding in report["findings"]:
            lines.append(f"- {finding}")
    lines.extend(["", "## Failed Operations"])
    failures = report["failed_operations"]
    if not failures:
        lines.append("None.")
    else:
        for failure in failures:
            lines.append(f"- {failure}")
    lines.extend(["", "## Recommendations"])
    if not report["recommendations"]:
        lines.append("No recommendations recorded.")
    else:
        for recommendation in report["recommendations"]:
            lines.append(f"- {recommendation}")
    lines.extend(["", "## Actions", ""])
    if not report["actions"]:
        lines.append("No actions recorded.")
    else:
        for action in report["actions"]:
            lines.append(f"- {action}")
    lines.extend(["", "## SonarQube", f"```json\n{report['sonar']}\n```"])
    return "\n".join(lines) + "\n"
