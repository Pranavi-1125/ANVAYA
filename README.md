# ANVAYA

ANVAYA is the infrastructure and orchestration subsystem for a codebase guardian.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e .
copy .env.example .env
pytest
python main.py
streamlit run dashboard.py
```

## Team A agent contract

Register each agent through `Orchestrator.register_agent(name, implementation)`.
An implementation may expose `run(context: dict) -> dict` or be a callable.

```python
from src.core.orchestrator import Orchestrator

class DocumentationAgent:
    def run(self, context):
        return {
            "agent": "Documentation Analyst",
            "status": "success",
            "findings": [],
            "recommendations": [],
            "actions_taken": [],
            "metadata": {},
        }

orchestrator = Orchestrator()
orchestrator.register_agent("Documentation Analyst", DocumentationAgent())
```

Supported statuses are `success`, `warning`, `failed`, and `skipped`.
The orchestrator validates result shape and records findings/actions.

## Approval and Git safety

Set `ANVAYA_EXECUTION_APPROVAL=true` only after a human approves modifications.
Git integration refuses dirty worktrees and never pushes directly to the default branch.
No agent may use shell commands through this infrastructure; arbitrary AI-generated commands are not executed.

## Omega

The Omega package name `omega` resolves to symbolic temporal-logic software in some public package indexes, not a confirmed cloud orchestration SDK.
ANVAYA therefore uses a local, provider-independent backend by default and defines `OmegaAdapter` as an explicit optional integration boundary.
An actual Omega deployment must provide its confirmed official package/API and must be added in `OmegaAdapter.execute` only after SDK verification.
Set `ANVAYA_OMEGA_ENABLED=true` only when the official SDK is installed and this boundary is implemented.

## Configuration

Copy `.env.example` to `.env`. GitHub and SonarQube credentials are optional; missing configuration is reported as unavailable rather than fabricated as success.

## Persistence and recovery

SQLite state is stored at `ANVAYA_DB_PATH`. Checkpoints are created after each workflow stage.
Resume an incomplete execution by calling `await orchestrator.execute(execution_id, resume=True)`.
Recovery skips agents already recorded as successful/warning/skipped and records the recovery attempt.
