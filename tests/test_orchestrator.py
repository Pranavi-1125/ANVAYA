import asyncio

from src.config.settings import Settings
from src.core.orchestrator import Orchestrator


def test_orchestrator_runs_registered_agents(tmp_path):
    settings = Settings(database_path=tmp_path / "state.db")
    agents = {
        "Documentation Analyst": lambda context: {
            "agent": "Documentation Analyst",
            "status": "success",
            "findings": [{"kind": "docs"}],
            "recommendations": [{"text": "Update README"}],
            "actions_taken": [],
            "metadata": {},
        },
        "Test Reliability Analyst": lambda context: {
            "agent": "Test Reliability Analyst",
            "status": "success",
            "findings": [],
            "recommendations": [],
            "actions_taken": [],
            "metadata": {"test_pass_rate": 1.0},
        },
        "Documentation Updater": lambda context: {
            "agent": "Documentation Updater",
            "status": "skipped",
            "findings": [],
            "recommendations": [],
            "actions_taken": [],
            "metadata": {"reason": "approval not provided"},
        },
        "Fix and Verification Agent": lambda context: {
            "agent": "Fix and Verification Agent",
            "status": "skipped",
            "findings": [],
            "recommendations": [],
            "actions_taken": [],
            "metadata": {"reason": "approval not provided"},
        },
    }
    orchestrator = Orchestrator(settings, agents)
    result = asyncio.run(orchestrator.execute("test-execution"))
    assert result["status"] == "completed"
    assert result["execution_id"] == "test-execution"
    assert "report" in result
