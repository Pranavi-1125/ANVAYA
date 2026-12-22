import asyncio
from pathlib import Path

from src.config.settings import Settings
from src.core.orchestrator import Orchestrator


def test_factory_agents_execute_on_real_repository(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# Demo\n", encoding="utf-8")
    settings = Settings(
        database_path=tmp_path / "state.db",
        autonomous_duration_seconds=1,
        agent_retries=0,
    )
    orchestrator = Orchestrator(settings)
    orchestrator.agents["Test Reliability Analyst"].run({
        "repository_path": str(tmp_path),
        "repeated_runs": 1,
    })
    result = asyncio.run(orchestrator.execute(
        "factory-integration",
        {"repository_path": str(tmp_path), "repeated_runs": 1},
    ))
    assert result["execution_id"] == "factory-integration"
    agent_names = {run["agent"] for run in result["agents"]}
    assert "Documentation Analyst" in agent_names
    assert "Test Reliability Analyst" in agent_names
    assert "Documentation Updater" in agent_names
    assert "Fix and Verification Agent" in agent_names
