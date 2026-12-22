from src.core.state_manager import StateManager


def test_checkpoint_and_recovery(tmp_path):
    state = StateManager(tmp_path / "anvaya.db")
    state.create_execution("exec-1", {"repository": "owner/repo"})
    state.record_agent_run("exec-1", "Documentation Analyst", "exec-1:doc", "success", {"status": "success"})
    state.checkpoint("exec-1", "documentation_analysis", ["Documentation Analyst"])
    assert state.completed_agents("exec-1") == ["Documentation Analyst"]
    assert state.latest_checkpoint("exec-1")["stage"] == "documentation_analysis"
