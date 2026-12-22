"""Safe documentation update agent."""

from __future__ import annotations

import difflib
import os
import shutil
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent


class DocumentationUpdaterAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("DocumentationUpdaterAgent")

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        context = self.validate_context(context)
        root = Path(context.get("repository_path", context.get("repo_path", "."))).resolve()
        mode = str(context.get("mode", "DRY_RUN")).upper()
        approved = bool(context.get("approved", False))
        findings = context.get("findings", [])
        try:
            if mode not in {"DRY_RUN", "APPLY"}:
                raise ValueError("mode must be DRY_RUN or APPLY")
            if not root.is_dir():
                raise NotADirectoryError(f"Repository path does not exist: {root}")
            target = self._resolve_target(root, context.get("documentation_file"))
            if target is None:
                return self.success(
                    status="skipped",
                    recommendations=[{"action": "Provide a documentation_file or add README.md"}],
                    metadata={"mode": mode, "reason": "No relevant documentation file"},
                )
            original = target.read_text(encoding="utf-8")
            proposed = self._generate_markdown(original, findings)
            rel = target.relative_to(root).as_posix()
            diff = "".join(difflib.unified_diff(
                original.splitlines(keepends=True),
                proposed.splitlines(keepends=True),
                fromfile=f"a/{rel}",
                tofile=f"b/{rel}",
            ))
            validation = self._validate_markdown(proposed)
            actions: list[str] = []
            applied = False

            if mode == "APPLY":
                if not approved:
                    return self.success(
                        status="skipped",
                        actions_taken=["Generated proposed documentation diff"],
                        recommendations=[{"action": "Set approved=true to apply the change"}],
                        metadata={"mode": mode, "applied": False, "diff": diff, "validation": validation},
                    )
                if proposed == original:
                    actions.append("No documentation change was necessary")
                else:
                    backup = target.with_suffix(target.suffix + ".bak")
                    shutil.copy2(target, backup)
                    temporary = target.with_name(target.name + ".anvaya.tmp")
                    temporary.write_text(proposed, encoding="utf-8")
                    os.replace(temporary, target)
                    actions.append(f"Applied documentation update and created backup {backup.name}")
                    applied = True

            return self.success(
                actions_taken=actions or ["Generated proposed documentation diff"],
                recommendations=[{"action": "Review the diff before approving"}] if mode == "DRY_RUN" else [],
                metadata={"mode": mode, "applied": applied, "diff": diff, "validation": validation, "target": rel},
                status="warning" if validation else "success",
            )
        except BaseException as exc:
            return self.failed(exc)

    def _resolve_target(self, root: Path, documentation_file: str | None) -> Path | None:
        if documentation_file:
            target = (root / documentation_file).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                raise PermissionError("Documentation target must remain inside the repository")
            if target.suffix.lower() != ".md":
                raise ValueError("Documentation target must be a Markdown file")
            return target if target.exists() else None
        for candidate in (root / "README.md", root / "README.MD", root / "docs" / "README.md"):
            if candidate.exists():
                return candidate
        return None

    def _generate_markdown(self, original: str, findings: list[Any]) -> str:
        items: list[str] = []
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            category = finding.get("finding_category", "")
            description = finding.get("description", "")
            action = finding.get("recommended_action", "")
            if category and description:
                items.append(f"- {description} Recommended: {action}")
        if not items:
            return original
        marker = "<!-- ANVAYA: proposed documentation improvements -->"
        if marker in original:
            return original
        block = "\n".join(items)
        return original.rstrip() + f"\n\n{marker}\n## Proposed Documentation Improvements\n{block}\n"

    def _validate_markdown(self, text: str) -> list[str]:
        issues: list[str] = []
        if text.count("```") % 2:
            issues.append("Unbalanced fenced code blocks")
        if "\x00" in text:
            issues.append("Markdown contains a null byte")
        return issues
