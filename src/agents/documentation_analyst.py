"""Documentation analysis agent."""

from __future__ import annotations

import ast
import re
import uuid
from pathlib import Path
from typing import Any, Iterable

from src.agents.base_agent import BaseAgent
from src.core.agent_interfaces import Finding


class DocumentationAnalystAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("DocumentationAnalystAgent")

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        context = self.validate_context(context)
        root = Path(context.get("repository_path", context.get("repo_path", "."))).resolve()
        try:
            if not root.is_dir():
                raise NotADirectoryError(f"Repository path does not exist or is not a directory: {root}")
            findings = self._analyse(root)
            recommendations = [{
                "priority": "high" if finding.severity in {"critical", "high"} else "medium",
                "file_path": finding.file_path,
                "action": finding.recommended_action,
                "finding_id": finding.finding_id,
            } for finding in findings]
            return self.success(
                findings=findings,
                recommendations=recommendations,
                actions_taken=["Scanned Markdown documentation", "Parsed Python public symbols", "Checked relative links"],
                metadata={"repository_path": str(root), "finding_count": len(findings)},
                status="warning" if findings else "success",
            )
        except BaseException as exc:
            return self.failed(exc)

    def _iter_files(self, root: Path, suffixes: set[str]) -> Iterable[Path]:
        ignored = {".git", ".venv", "venv", "__pycache__", "node_modules", ".tox", "dist", "build"}
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in suffixes:
                if not any(part in ignored for part in path.parts):
                    yield path

    def _analyse(self, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        public_symbols: dict[str, set[str]] = {}
        for path in self._iter_files(root, {".py"}):
            try:
                source = path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(path))
            except (OSError, UnicodeDecodeError, SyntaxError):
                continue
            rel = path.relative_to(root).as_posix()
            public_symbols[rel] = set()
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                    public_symbols[rel].add(node.name)
                    if ast.get_docstring(node, clean=False) is None:
                        findings.append(self._finding(rel, "missing-public-docstring", "medium",
                            f"Public function '{node.name}' has no docstring.",
                            f"{rel}:{node.lineno} is public and ast.get_docstring() returned None.",
                            f"Add a concise docstring describing parameters and return value for '{node.name}'."))
                elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                    public_symbols[rel].add(node.name)
                    if ast.get_docstring(node, clean=False) is None:
                        findings.append(self._finding(rel, "missing-public-docstring", "medium",
                            f"Public class '{node.name}' has no docstring.",
                            f"{rel}:{node.lineno} is public and ast.get_docstring() returned None.",
                            f"Add a class docstring describing the purpose of '{node.name}'."))
                    for member in node.body:
                        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and not member.name.startswith("_"):
                            public_symbols[rel].add(f"{node.name}.{member.name}")
                            if ast.get_docstring(member, clean=False) is None:
                                findings.append(self._finding(rel, "missing-public-docstring", "low",
                                    f"Public method '{node.name}.{member.name}' has no docstring.",
                                    f"{rel}:{member.lineno} is public and ast.get_docstring() returned None.",
                                    f"Add a docstring for '{node.name}.{member.name}'."))

        all_symbols = {symbol for symbols in public_symbols.values() for symbol in symbols}
        for path in self._iter_files(root, {".md"}):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = path.relative_to(root).as_posix()
            for match in re.finditer(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]+)?\)", text):
                target = match.group(1)
                if re.match(r"[a-z]+://", target, re.I) or target.startswith(("mailto:", "#")):
                    continue
                decoded = target.replace("%20", " ")
                destination = (path.parent / decoded).resolve()
                try:
                    destination.relative_to(root.resolve())
                except ValueError:
                    continue
                if not destination.exists():
                    line = text.count("\n", 0, match.start()) + 1
                    findings.append(self._finding(rel, "broken-relative-link", "high",
                        f"Broken relative Markdown link '{target}'.",
                        f"{rel}:{line} links to '{decoded}', which does not exist.",
                        f"Correct or remove the link target '{target}'.", 0.98))
            for symbol in set(re.findall(r"`([A-Za-z_][A-Za-z0-9_.]*)`", text)):
                leaf = symbol.rsplit(".", 1)[-1]
                if leaf not in all_symbols and symbol not in all_symbols:
                    findings.append(self._finding(rel, "potentially-outdated-documentation", "low",
                        f"Documentation references '{symbol}', but no matching public symbol was found.",
                        f"{rel} contains the backtick reference '{symbol}'.",
                        "Verify that the documented symbol exists and update or remove the reference if outdated.",
                        0.6))
        return findings

    @staticmethod
    def _finding(file_path: str, category: str, severity: str, description: str,
                 evidence: str, action: str, confidence: float = 0.9) -> Finding:
        digest = uuid.uuid5(uuid.NAMESPACE_URL, f"{file_path}:{category}:{description}").hex[:8]
        return Finding(
            finding_id=f"DOC-{digest}",
            file_path=file_path,
            finding_category=category,
            severity=severity,
            description=description,
            evidence=evidence,
            recommended_action=action,
            confidence=confidence,
        )
