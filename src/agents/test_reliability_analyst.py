"""Pytest test reliability analysis agent."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent


class TestReliabilityAnalystAgent(BaseAgent):
    __test__ = False

    def __init__(self) -> None:
        super().__init__("TestReliabilityAnalystAgent")

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        context = self.validate_context(context)
        root = Path(context.get("repository_path", context.get("repo_path", "."))).resolve()
        repeated_runs = max(1, int(context.get("repeated_runs", 3)))
        timeout = max(1, int(context.get("timeout_seconds", 120)))
        slow_threshold = float(context.get("slow_threshold_seconds", 1.0))
        try:
            if not root.is_dir():
                raise NotADirectoryError(f"Repository path does not exist: {root}")
            reports: list[dict[str, Any]] = []
            for test_file in self._discover(root):
                relative_file = test_file.relative_to(root).as_posix()
                for test_name in self._test_names(test_file):
                    node_id = f"{relative_file}::{test_name}"
                    outcomes: list[str] = []
                    durations: list[float] = []
                    failures: list[str] = []
                    for _ in range(repeated_runs):
                        result = self._execute(root, node_id, timeout)
                        outcomes.append(result["outcome"])
                        durations.append(result["duration"])
                        if result["failure"]:
                            failures.append(result["failure"])
                    pass_count = outcomes.count("pass")
                    fail_count = outcomes.count("fail")
                    average_duration = sum(durations) / len(durations)
                    if pass_count and fail_count:
                        classification = "potentially_flaky"
                    elif fail_count:
                        classification = "consistent_failure"
                    elif average_duration >= slow_threshold:
                        classification = "slow"
                    else:
                        classification = "stable"
                    reports.append({
                        "test_name": test_name,
                        "test_file": relative_file,
                        "execution_count": repeated_runs,
                        "pass_count": pass_count,
                        "fail_count": fail_count,
                        "duration": round(average_duration, 4),
                        "failure_messages": list(dict.fromkeys(failures)),
                        "reliability_classification": classification,
                    })

            findings: list[dict[str, Any]] = []
            for report in reports:
                if report["reliability_classification"] in {"potentially_flaky", "consistent_failure", "slow"}:
                    findings.append({
                        "finding_id": f"TEST-{len(findings) + 1:04d}",
                        "file_path": report["test_file"],
                        "finding_category": "test_reliability",
                        "severity": "high" if report["reliability_classification"] != "slow" else "medium",
                        "description": f"Test '{report['test_name']}' is classified as {report['reliability_classification']}.",
                        "evidence": (
                            f"{report['pass_count']} passed and {report['fail_count']} failed across "
                            f"{report['execution_count']} runs; average duration {report['duration']} seconds."
                        ),
                        "recommended_action": "Investigate isolation, timing, external dependencies, or slow setup.",
                        "confidence": 0.75 if report["reliability_classification"] == "potentially_flaky" else 0.9,
                    })
            return self.success(
                findings=findings,
                recommendations=[{"action": "Review the reliability report and isolate suspect tests"}] if findings else [],
                actions_taken=[f"Discovered {len(reports)} tests", f"Executed pytest ({repeated_runs} run(s) per test)"],
                metadata={"test_reports": reports, "slow_threshold_seconds": slow_threshold},
                status="warning" if findings else "success",
            )
        except BaseException as exc:
            return self.failed(exc)

    def _discover(self, root: Path) -> list[Path]:
        ignored = {".git", ".venv", "venv", "__pycache__", "node_modules"}
        return sorted(path for path in root.rglob("test_*.py")
                      if path.is_file() and not any(part in ignored for part in path.parts))

    def _test_names(self, test_file: Path) -> list[str]:
        try:
            tree = ast.parse(test_file.read_text(encoding="utf-8"), filename=str(test_file))
        except (OSError, UnicodeDecodeError, SyntaxError):
            return []
        names: list[str] = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                names.append(node.name)
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                for member in node.body:
                    if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name.startswith("test"):
                        names.append(f"{node.name}::{member.name}")
        return names

    def _execute(self, root: Path, node_id: str, timeout: int) -> dict[str, Any]:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(root / "src") + os.pathsep + env.get("PYTHONPATH", "")
        started = time.monotonic()
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", node_id],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            output = (result.stdout + "\n" + result.stderr).strip()
            outcome = "pass" if result.returncode == 0 else "fail"
            failure = "\n".join([line for line in output.splitlines() if line.strip()][-40:])
            if outcome == "pass":
                failure = ""
        except subprocess.TimeoutExpired as exc:
            outcome = "fail"
            output = ((exc.stdout or "") + "\n" + (exc.stderr or "")).strip()
            failure = "Test execution timed out.\n" + output[-2000:]
        return {"outcome": outcome, "duration": time.monotonic() - started, "failure": failure}
