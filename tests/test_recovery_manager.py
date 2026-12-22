from src.core.recovery_manager import RecoveryManager
from src.core.state_manager import StateManager


def test_recovery_plan_uses_completed_checkpoint(tmp_path):
    state = StateManager(tmp_path / "state.db")
    state.create_execution("recovery-exec")
    state.record_agent_run("recovery-exec", "Documentation Analyst", "run-doc", "success")
    state.checkpoint("recovery-exec", "documentation_analysis", ["Documentation Analyst"])
    recovery = RecoveryManager(state)
    plan = recovery.recovery_plan("recovery-exec")
    assert "Documentation Analyst" in plan["completed_agents"]
