from src.core.state_manager import StateManager


class RecoveryManager:
    def __init__(self, state: StateManager, max_attempts: int = 3):
        self.state = state
        self.max_attempts = max_attempts

    def recoverable_executions(self) -> list[str]:
        return self.state.incomplete_executions()

    def recovery_plan(self, execution_id: str) -> dict:
        checkpoint = self.state.latest_checkpoint(execution_id)
        completed = set(self.state.completed_agents(execution_id))
        if checkpoint:
            completed.update(checkpoint["completed_agents"])
        return {
            "execution_id": execution_id,
            "checkpoint": checkpoint,
            "completed_agents": sorted(completed),
        }

    def mark_recovery_attempt(self, execution_id: str) -> None:
        summary = self.state.execution_summary(execution_id)
        metadata = summary.get("metadata", {}) if summary else {}
        attempts = int(metadata.get("recovery_attempts", 0)) + 1
        metadata["recovery_attempts"] = attempts
        metadata["recovery_policy"] = "resume-completed-checkpoint"
        self.state.update_execution(execution_id, status="recovering", metadata=metadata)
