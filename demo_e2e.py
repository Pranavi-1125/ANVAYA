import asyncio
import json
import uuid
from pathlib import Path

from src.config.logging_config import configure_logging
from src.config.settings import Settings
from src.core.orchestrator import Orchestrator


async def run() -> dict:
    configure_logging()
    settings = Settings.load()
    settings = Settings(
        **{**settings.__dict__, "database_path": Path("./data/anvaya-demo.db"),
           "autonomous_duration_seconds": 1, "agent_retries": 0,
           "execution_approval": False}
    )
    orchestrator = Orchestrator(settings)
    return await orchestrator.execute(
        f"anvaya-e2e-{uuid.uuid4().hex[:8]}",
        {"repository_path": str(Path(".").resolve()), "repeated_runs": 1},
    )


if __name__ == "__main__":
    evidence = asyncio.run(run())
    print(json.dumps({
        "execution_id": evidence["execution_id"],
        "status": evidence["status"],
        "stage": evidence["current_stage"],
        "agents": [run["agent"] for run in evidence["agents"]],
        "finding_count": len(evidence["findings"]),
        "report": evidence["report"],
        "sonar": evidence["sonar"],
        "tirion": evidence["tirion"],
        "omega": evidence["omega"],
    }, indent=2))
