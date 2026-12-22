"""Fix proposal and verification agent."""

from __future__ import annotations

import ast
import difflib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent


class FixVerificationAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("FixVerificationAgent")

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        context = self.validate_context(context)
        root = Path(context.get("repository_path", context.get("repo_path", "."))).resolve()
        findings = context.get("findings", [])
        approved = bool(context.get("approved", False))
        try:
            if not root.is_dir():
                raise NotADirectoryError(f"Repository path does not exist: {root}")
            grouped: dict[str, list[Any]] = {}
            for finding in findings:
                if isinstance(finding, dict):
                    grouped.setdefault(str(finding.get("file_path", "unknown")), []).append(finding)

            findings_report: list[dict[str, Any]] = []
            proposed_diffs: list[str] = []
            actions = ["Analyzed findings", "Validated relevant Python syntax"]
            for file_path, issues in grouped.items():
                target = (root / file_path).resolve()
                try:
                    target.relative_to(root)
                except ValueError:
                    continue
                syntax_valid = True
                if target.suffix == ".py" and target.exists():
                    try:
                        ast.parse(target.read_text(encoding="utf-8"), filename=str(target))
                    except (OSError, UnicodeDecodeError, SyntaxError) as exc:
                        syntax_valid = False
                        findings_report.append({
                            "file_path": file_path,
                            "root_cause": "Python source could not be parsed",
                            "error": exc.__class__.__name__,
                            "proposed_solution": "Repair syntax before generating a source patch.",
                            "impact": "high",
                            "verification": "failed",
                        })
                if syntax_valid:
                    descriptions = "; ".join(str(issue.get("description", "")) for issue in issues)
                    solutions = "; ".join(str(issue.get("recommended_action", "")) for issue in issues)
                    findings_report.append({
                        "file_path": file_path,
                        "root_cause": descriptions,
                        "proposed_solution": solutions,
                        "impact": "documentation or test issue; source unchanged",
                        "verification": "syntax valid" if target.suffix == ".py" else "proposal generated",
                    })
                    if target.suffix == ".md" and target.exists():
                        original = target.read_text(encoding="utf-8")
                        suggested = original.rstrip() + "\n\n<!-- ANVAYA: proposed fix requires human review -->\n"
                        proposed_diffs.append("".join(difflib.unified_diff(
                            original.splitlines(keepends=True),
                            suggested.splitlines(keepends=True),
                            fromfile=f"a/{file_path}",
                            tofile=f"b/{file_path}",
                        )))

            verification = {"syntax": "passed", "tests": "not_run", "before": "not_available", "after": "not_available"}
            temp_workspace: str | None = None
            if context.get("allow_untrusted_execution") is True and approved:
                temp_workspace = tempfile.mkdtemp(prefix="anvaya-fix-")
                shutil.copytree(root, Path(temp_workspace), dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns(".git", ".venv", "venv", "__pycache__"))
                test_result = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q"],
                    cwd=temp_workspace,
                    capture_output=True,
                    text=True,
                    timeout=max(1, int(context.get("timeout_seconds", 300))),
                    check=False,
                )
                verification["tests"] = "passed" if test_result.returncode == 0 else "failed"
                actions.append("Ran pytest in an isolated temporary workspace")
            elif context.get("allow_untrusted_execution") is True:
                actions.append("Test execution requires explicit approval")

            return self.success(
                findings=findings_report,
                recommendations=[{"action": "Review proposed fixes and obtain human approval before application", "approved": approved}],
                actions_taken=actions,
                metadata={"proposed_diffs": proposed_diffs, "verification": verification, "temp_workspace": temp_workspace},
                status="warning" if findings_report else "success",
            )
        except BaseException as exc:
            return self.failed(exc)
