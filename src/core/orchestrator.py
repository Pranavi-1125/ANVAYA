import asyncio
import logging
import time
import uuid
from collections.abc import Callable
from typing import Any

from src.config.settings import Settings
from src.core.execution_manager import ExecutionManager
from src.core.models import AgentResult
from src.core.pipeline import default_workflow
from src.core.recovery_manager import RecoveryManager
from src.core.state_manager import StateManager
from src.integrations.github_client import GitHubClient
from src.integrations.omega_adapter import OmegaAdapter
from src.integrations.sonar_client import SonarClient, SonarUnavailable
from src.integrations.tirion_adapter import TirionAdapter
from src.agents.agent_factory import AgentFactory
from src.reporting.report_generator import ReportGenerator


class Orchestrator:
    def __init__(self, settings: Settings | None = None, agents: dict[str, Callable] | None = None):
        self.settings = settings or Settings.load()
        self.state = StateManager(self.settings.database_path)
        self.execution_manager = ExecutionManager(self.settings.max_workers)
        self.recovery = RecoveryManager(self.state)
        self.workflow = default_workflow()
        self.workflow.validate_dependencies()
        self.agents = dict(agents or {})
        if not self.agents:
            self.agents = self._default_factory_agents()
        self.github = GitHubClient(self.settings.repository, self.settings.github_token)
        self.sonar = SonarClient(
            self.settings.sonar_host_url,
            self.settings.sonar_project_key,
            self.settings.sonar_token,
        )
        self.omega = OmegaAdapter(
            self.settings.omega_enabled,
            self.settings.omega_endpoint,
            self.settings.omega_api_key,
        )
        self.tirion = TirionAdapter(
            self.settings.tirion_enabled,
            self.settings.tirion_executable,
        )
        self.report_generator = ReportGenerator("./reports")
        self._cancelled = False
        self.logger = logging.getLogger("anvaya.orchestrator")

    @staticmethod
    def _default_factory_agents() -> dict[str, Callable]:
        return {
            "Documentation Analyst": AgentFactory.create("documentation_analyst"),
            "Documentation Updater": AgentFactory.create("documentation_updater"),
            "Test Reliability Analyst": AgentFactory.create("test_reliability_analyst"),
            "Fix and Verification Agent": AgentFactory.create("fix_verification"),
        }

    def register_agent(self, name: str, agent: Callable) -> None:
        if not callable(agent):
            raise TypeError("Agent must be callable")
        if not hasattr(agent, "run") and not hasattr(agent, "__call__"):
            raise TypeError("Agent must implement run(context)")
        self.agents[name] = agent

    def _run_agent(self, agent: Any, context: dict[str, Any]) -> Any:
        if hasattr(agent, "run"):
            return agent.run(context)
        return agent(context)

    async def execute(self, execution_id: str | None = None, context: dict[str, Any] | None = None,
                      resume: bool = False) -> dict[str, Any]:
        execution_id = execution_id or str(uuid.uuid4())
        context = dict(context or {})
        context.update({
            "execution_id": execution_id,
            "repository": self.settings.repository,
            "approval": self.settings.execution_approval,
            "approved": self.settings.execution_approval,
            "repository_path": context.get("repository_path", "./workspace/repository"),
            "repeated_runs": int(context.get("repeated_runs", 3)),
            "allow_untrusted_execution": bool(context.get("allow_untrusted_execution", False)),
            "mode": "APPLY" if self.settings.execution_approval else "DRY_RUN",
        })
        if resume:
            self.recovery.mark_recovery_attempt(execution_id)
        else:
            self.state.create_execution(execution_id, {
                "repository": self.settings.repository,
                "backend": "omega" if self.omega.available() else "local",
            })

        completed = set()
        if resume:
            completed.update(self.recovery.recovery_plan(execution_id)["completed_agents"])

        self._cancelled = False
        collected: dict[str, AgentResult] = {}
        sonar_result: dict[str, Any] = {"status": "unavailable", "message": "Not configured"}

        for task in self.workflow.tasks:
            if self._cancelled:
                self.state.update_execution(execution_id, status="cancelled", current_stage="cancelled")
                break
            if task.name in completed:
                continue

            self.state.update_execution(execution_id, current_stage=task.stage)

            try:
                if task.name == "repository_initialisation":
                    if self.settings.repository:
                        metadata = self.github.repository_metadata()
                        context["repository_metadata"] = metadata
                    else:
                        context["repository_metadata"] = {"status": "not_configured"}
                    if self.omega.available():
                        try:
                            context["omega_trace"] = await self.omega.execute(self.workflow, context)
                        except Exception as exc:
                            context["omega_trace"] = {
                                "status": "unavailable",
                                "message": str(exc),
                            }
                elif task.name == "github_repository_inspection":
                    if self.settings.repository:
                        context["repository_inspection"] = self.github.inspect_or_clone("./workspace/repository")
                        context["repository_path"] = context["repository_inspection"]["path"]
                    else:
                        context["repository_inspection"] = {"status": "not_configured"}
                        context["repository_path"] = str(context.get("repository_path", "."))
                elif task.name == "tirion_patch_generation":
                    tirion_status = self.tirion.status()
                    context["tirion"] = tirion_status
                    if tirion_status["status"] == "available":
                        try:
                            context["tirion_patch"] = self.tirion.generate_patch(
                                context["repository_path"],
                                "Generate reviewable patches for the aggregated ANVAYA findings.",
                            )
                        except Exception as exc:
                            context["tirion_patch"] = {
                                "status": "unavailable",
                                "patches": [],
                                "diff": "",
                                "message": str(exc),
                            }
                    else:
                        context["tirion_patch"] = {
                            "status": "skipped",
                            "patches": [],
                            "diff": "",
                            "message": tirion_status["message"],
                        }
                elif task.name == "sonarqube_quality_analysis":
                    if self.settings.sonar_project_key:
                        sonar_result = self.sonar.snapshot()
                    else:
                        sonar_result = {"status": "unavailable", "message": "SonarQube project is not configured"}
                elif task.name in ("result_collection", "report_generation"):
                    pass
                else:
                    agent = self.agents.get(task.name)
                    if agent is None:
                        result = AgentResult(
                            agent=task.name,
                            status="skipped",
                            metadata={"reason": "Agent implementation not registered"},
                        )
                    else:
                        started = time.monotonic()
                        attempts = 0
                        last_error: Exception | None = None
                        payload: dict[str, Any] | None = None
                        try:
                            while attempts <= self.settings.agent_retries:
                                attempts += 1
                                try:
                                    payload = self._run_agent(agent, context)
                                    result = AgentResult.validate(task.name, payload)
                                    if result.status.value != "failed":
                                        break
                                    last_error = RuntimeError(result.error or f"Agent {task.name} returned failed")
                                except Exception as exc:
                                    last_error = exc
                                    result = AgentResult(
                                        agent=task.name,
                                        status="failed",
                                        error=str(exc),
                                    )
                                if attempts <= self.settings.agent_retries:
                                    self.state.record_metric(
                                        execution_id,
                                        f"{task.name}.retry",
                                        float(attempts),
                                    )
                            if result.status == "failed" and last_error is not None:
                                self.logger.warning("Agent %s exhausted %s attempts: %s",
                                                    task.name, attempts, last_error)
                            context["findings"] = context.get("findings", []) + result.findings
                            context["recommendations"] = context.get("recommendations", []) + result.recommendations
                            context[f"{task.name}_result"] = payload or {
                                "agent": result.agent,
                                "status": result.status.value,
                                "findings": result.findings,
                                "recommendations": result.recommendations,
                                "actions_taken": result.actions_taken,
                                "metadata": result.metadata,
                                "error": result.error,
                            }
                        except Exception as exc:
                            self.logger.exception("Agent %s failed", task.name)
                            result = AgentResult(
                                agent=task.name,
                                status="failed",
                                error=str(exc),
                            )
                        finally:
                            duration = time.monotonic() - started
                            self.state.record_metric(execution_id, f"{task.name}.duration_seconds", duration)
                    collected[task.name] = result
                    result_payload = {
                        "agent": result.agent,
                        "status": result.status.value,
                        "findings": result.findings,
                        "recommendations": result.recommendations,
                        "actions_taken": result.actions_taken,
                        "metadata": result.metadata,
                        "error": result.error,
                    }
                    self.state.record_agent_run(
                        execution_id,
                        task.name,
                        f"{execution_id}:{task.name}",
                        result.status.value,
                        result_payload,
                        result.error,
                    )
                    self.state.add_findings(execution_id, task.name, result.findings)
                    self.state.add_actions(execution_id, task.name, result.actions_taken)
            except SonarUnavailable as exc:
                sonar_result = {"status": "unavailable", "message": str(exc)}
                self.logger.warning("SonarQube unavailable: %s", exc)
            except Exception as exc:
                self.logger.exception("Workflow stage %s failed", task.name)
                self.state.record_agent_run(
                    execution_id, task.name, f"{execution_id}:{task.name}",
                    "failed", error=str(exc),
                )

            completed.add(task.name)
            self.state.checkpoint(execution_id, task.stage, sorted(completed), {
                "sonar": sonar_result,
                "completed_task": task.name,
            })

        final_status = "cancelled" if self._cancelled else "completed"
        gate_status = None
        if isinstance(sonar_result, dict):
            quality_gate = sonar_result.get("quality_gate")
            if isinstance(quality_gate, dict):
                gate_status = quality_gate.get("status")
        if gate_status == "ERROR":
            final_status = "quality_gate_failed"
        if not self._cancelled:
            self.state.update_execution(execution_id, status=final_status, current_stage="completed")
        summary = self.state.execution_summary(execution_id)
        report = self.report_generator.generate(summary, sonar_result)
        self.state.checkpoint(execution_id, "report_generation", sorted(completed), {
            "report": report,
        })
        summary["report"] = report
        summary["sonar"] = sonar_result
        summary["omega"] = context.get("omega_trace", {"status": "disabled"})
        summary["tirion"] = context.get("tirion_patch", {"status": "disabled"})
        return summary

    def cancel(self) -> None:
        self._cancelled = True
