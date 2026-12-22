from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentStatus(str, Enum):
    SUCCESS = "success"
    WARNING = "warning"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentResult:
    agent: str
    status: AgentStatus
    findings: list[dict[str, Any]] = field(default_factory=list)
    recommendations: list[dict[str, Any]] = field(default_factory=list)
    actions_taken: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.status, str):
            self.status = AgentStatus(self.status)

    @classmethod
    def validate(cls, agent: str, payload: Any) -> "AgentResult":
        if not isinstance(payload, dict):
            raise ValueError(f"Agent {agent} returned non-object result")
        status_value = payload.get("status", "failed")
        try:
            status = AgentStatus(status_value)
        except ValueError as exc:
            raise ValueError(f"Invalid status {status_value!r} from agent {agent}") from exc
        for key in ("findings", "recommendations", "actions_taken"):
            if not isinstance(payload.get(key, []), list):
                raise ValueError(f"Agent {agent} returned non-list {key}")
        metadata = payload.get("metadata", {})
        if not isinstance(metadata, dict):
            raise ValueError(f"Agent {agent} returned invalid metadata")
        return cls(
            agent=str(payload.get("agent", agent)),
            status=status,
            findings=payload.get("findings", []),
            recommendations=payload.get("recommendations", []),
            actions_taken=payload.get("actions_taken", []),
            metadata=metadata,
            error=payload.get("error"),
        )
