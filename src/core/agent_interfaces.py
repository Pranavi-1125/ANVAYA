"""Pydantic contracts for ANVAYA's multi-agent interface."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

AgentStatus = Literal["success", "warning", "failed", "skipped"]


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_id: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    finding_category: str = Field(min_length=1)
    severity: Literal["critical", "high", "medium", "low", "info"]
    description: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    recommended_action: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    agent: str = Field(min_length=1)
    status: AgentStatus
    findings: list[dict[str, Any]] = Field(default_factory=list)
    recommendations: list[dict[str, Any]] = Field(default_factory=list)
    actions_taken: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, str] | None = None


class AgentInput(BaseModel):
    model_config = ConfigDict(extra="allow")
    context: dict[str, Any] = Field(default_factory=dict)
