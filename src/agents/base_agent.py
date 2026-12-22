"""Base implementation for all ANVAYA agents."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from src.core.agent_interfaces import AgentResponse


class BaseAgent(ABC):
    """Shared agent lifecycle and response construction."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.logger = logging.getLogger(f"anvaya.agents.{name}")

    @abstractmethod
    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        """Execute the agent and return a standard response."""

    def success(
        self,
        *,
        findings: list[Any] | None = None,
        recommendations: list[Any] | None = None,
        actions_taken: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        status: str = "success",
        error: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        response = AgentResponse(
            agent=self.name,
            status=status,
            findings=[item.model_dump() if hasattr(item, "model_dump") else dict(item) for item in findings or []],
            recommendations=[
                item.model_dump() if hasattr(item, "model_dump") else dict(item)
                for item in recommendations or []
            ],
            actions_taken=actions_taken or [],
            metadata=metadata or {},
            error=error,
        )
        return response.model_dump(exclude_none=True)

    def failed(self, exception: BaseException) -> dict[str, Any]:
        code = exception.__class__.__name__
        message = str(exception).replace("\r", " ").replace("\n", " ").strip()
        self.logger.exception("Agent %s failed", self.name)
        return self.success(
            status="failed",
            error={"code": code, "message": message or "Unexpected agent failure"},
        )

    def load_prompt(self, filename: str) -> str:
        prompt_path = Path(__file__).with_name("prompts") / filename
        try:
            return prompt_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RuntimeError(f"Unable to load agent prompt: {filename}") from exc

    def validate_context(self, context: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(context, dict):
            raise TypeError("Agent context must be a dictionary")
        return context
